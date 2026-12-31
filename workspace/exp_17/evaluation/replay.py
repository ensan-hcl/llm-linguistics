from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from random import Random
from zipfile import ZipFile

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, predict

from ..experiment.observations import (
    WORKSPACE,
    Batch,
    History,
    through_exp15,
    through_exp16,
)
from .archive import (
    FLIPS_MEMBER,
    PACKAGE,
    bundle_package,
    digest,
    encode_repairs,
    pack_model,
    repair_keys,
    replace_member,
)
from .lexical_repertoire import Repertoire, scope_archive, surface_vocabulary
from .lexicon_encoding import normalize_packing
from .scoring import (
    consensus_errors,
    errors_in,
    examples_for,
    score_batch,
    training_cost,
)

REFERENCE = WORKSPACE / "exp_16"
OLD_FLIPS = "exp14/flips.bin"


def reference_archive(metadata: dict) -> bytes:
    checksum = metadata["archive_sha256"]
    archive = (REFERENCE / "models" / f"{checksum}.zip").read_bytes()
    if digest(archive) != checksum:
        raise ValueError(f"Invalid reference archive: {checksum}.")
    return archive


def final_reference(history: History) -> tuple[bytes, dict]:
    final = read_json(REFERENCE / "final" / "frozen.json")
    if history.digest != final["training_sha256"]:
        raise ValueError("The training data changed since exp16 was frozen.")
    model = final["model"]
    return reference_archive(model), model


def structural_archive(archive: bytes) -> bytes:
    with ZipFile(BytesIO(archive)) as source:
        pattern_members = [name for name in source.namelist() if name.endswith("/patterns.json")]
    if not pattern_members:
        return archive
    (patterns,) = pattern_members
    return replace_member(archive, patterns, b"[]")


def without_repairs(previous: bytes, current: bytes) -> tuple[bytes, bytes]:
    empty = encode_repairs(())
    return (
        replace_member(previous, OLD_FLIPS, empty),
        replace_member(current, FLIPS_MEMBER, empty),
    )


def verify_independence(
    archive: bytes, corpus: Sequence[Example], expected: Sequence[bool]
) -> dict[str, int]:
    ordered = list(zip(corpus, expected, strict=True))
    Random(17).shuffle(ordered)
    shuffled = predict(archive, [example for example, _ in ordered])
    for (example, answer), prediction in zip(ordered, shuffled, strict=True):
        if prediction != answer:
            raise ValueError(f"Shuffling changed the prediction for {example[1]!r}.")

    def verify_one(item: tuple[Example, bool]) -> None:
        example, answer = item
        if predict(archive, [example]) != [answer]:
            raise ValueError(f"A single query changed the prediction for {example[1]!r}.")

    with ThreadPoolExecutor(max_workers=5) as pool:
        for _ in pool.map(verify_one, ordered):
            pass
    return {"shuffled": len(ordered), "individual_processes": len(ordered)}


def verify_model(
    probes: list[str], *, require_equivalence: bool = False, independent_queries: bool = False
) -> dict:
    history = through_exp16()
    previous, reference = final_reference(history)
    current = pack_model()
    observed_texts = len(history.counts)
    corpus = [("text", text) for text in dict.fromkeys([*history.counts, *probes])]
    old_base, new_base = without_repairs(previous, current)
    comparisons = {}

    def compare_layer(name: str, left: bytes, right: bytes) -> tuple[list[bool], list[bool]]:
        old_answers = predict(left, corpus)
        new_answers = predict(right, corpus)
        changed = [
            text
            for (_, text), expected, actual in zip(corpus, old_answers, new_answers, strict=True)
            if expected != actual
        ]
        if require_equivalence and changed:
            raise ValueError(f"Changed {name} prediction for {changed[0]!r}.")
        old_errors = consensus_errors(corpus, old_answers, history.counts)
        new_errors = consensus_errors(corpus, new_answers, history.counts)
        comparisons[name] = {
            "changed": len(changed),
            "reference_errors": len(old_errors),
            "candidate_errors": len(new_errors),
            "fixed": len(old_errors - new_errors),
            "introduced": len(new_errors - old_errors),
        }
        return old_answers, new_answers

    compare_layer("structural", structural_archive(old_base), structural_archive(new_base))
    compare_layer("surface_patterns", old_base, new_base)
    old_answers, new_answers = compare_layer("executable", previous, current)
    previous_cost = training_cost(len(previous), history.counts, old_answers[:observed_texts])
    current_cost = training_cost(len(current), history.counts, new_answers[:observed_texts])
    if previous_cost.mdl_bytes != reference["training_mdl_bytes"]:
        raise ValueError("The reference training MDL changed.")
    result = {
        "training_texts": history.size[0],
        "training_judgments": history.size[1],
        "extra_probes": len(corpus) - history.size[0],
        "layers": comparisons,
        "reference_mdl_bytes": previous_cost.mdl_bytes,
        "refactored_mdl_bytes": current_cost.mdl_bytes,
        "refactored_zip_bytes": current_cost.theory_bytes,
        "reference_repair_keys": reference["literal_keys"],
        "refactored_repair_keys": len(repair_keys(current)),
        "refactored_sha256": digest(current),
    }
    if independent_queries:
        result["query_independence"] = verify_independence(current, corpus, new_answers)
    return result


def archive_components(archive: bytes) -> dict[str, int]:
    costs = dict.fromkeys(
        (
            "source_bytes",
            "lexicon_bytes",
            "literal_repair_bytes",
            "surface_rule_bytes",
            "other_bytes",
        ),
        0,
    )
    with ZipFile(BytesIO(archive)) as source:
        for member in source.infolist():
            name = Path(member.filename).name
            if name == "flips.bin":
                key = "literal_repair_bytes"
            elif name == "patterns.json":
                key = "surface_rule_bytes"
            elif name.endswith(".py") or name == "sources.bz2":
                key = "source_bytes"
            elif name.endswith(".bin"):
                key = "lexicon_bytes"
            else:
                key = "other_bytes"
            costs[key] += member.compress_size
    costs["zip_overhead_bytes"] = len(archive) - sum(costs.values())
    return costs


def compare_packing(
    repertoire: Repertoire | None = None, *, include_components: bool = False
) -> dict:
    history = through_exp16()
    previous, _ = final_reference(history)
    examples = [("text", text) for text in history.counts]
    vocabulary = surface_vocabulary(history.counts) if repertoire is not None else set()
    results = {}
    for name, archive, package in (
        ("exp16", previous, OLD_FLIPS.split("/")[0]),
        ("exp17", pack_model(), PACKAGE),
    ):
        expected = predict(archive, examples)
        if repertoire is not None:
            archive = scope_archive(archive, package, vocabulary, repertoire)
            if predict(archive, examples) != expected:
                raise ValueError(f"Changing the lexical repertoire changed a prediction of {name}.")
        bundled = bundle_package(archive, package)
        normalized = normalize_packing(bundled, package)
        sizes = {}
        components = {}
        for scheme, repacked in (
            ("per_file_mdl_bytes", archive),
            ("bundled_mdl_bytes", bundled),
            ("normalized_mdl_bytes", normalized),
        ):
            outputs = expected if scheme == "per_file_mdl_bytes" else predict(repacked, examples)
            if outputs != expected:
                raise ValueError(f"Repacking changed a prediction of {name}.")
            cost = training_cost(len(repacked), history.counts, outputs)
            sizes[scheme] = cost.mdl_bytes
            if include_components:
                components[scheme.removesuffix("_mdl_bytes")] = archive_components(repacked) | {
                    "mixed_judgment_bytes": round(cost.mixed_bits / 8, 6)
                }
        results[name] = sizes | {"components": components} if include_components else sizes
    return results


def verify_round(directory: Path, history: History) -> int:
    frozen = read_json(directory / "frozen.json")
    if history.digest != frozen["training_sha256"]:
        raise ValueError(f"Training data drift at {directory}.")
    batch = Batch.load(directory, history)
    saved_predictions = read_json(directory / "predictions.json")
    saved_scores = read_json(directory / "score.json")
    scored = {}
    for name, metadata in frozen["models"].items():
        checksum = metadata["archive_sha256"]
        if checksum not in scored:
            archive = reference_archive(metadata)
            actual = predict(archive, examples_for(batch))
            result = score_batch(archive, batch, actual, metadata["training_mdl_bytes"])
            scored[checksum] = actual, result
        actual, result = scored[checksum]
        if actual != saved_predictions[name] or result != saved_scores["models"][name]:
            raise ValueError(f"Historical forecasts or MDL changed for {name} at {directory}.")
    old_errors = saved_scores["adopted_errors"]
    new_errors = [
        {"text": error.text, "phenomenon": error.phenomenon, "expected": error.expected}
        for error in errors_in(batch, saved_predictions["adopted"])
    ]
    if old_errors != new_errors:
        raise ValueError(f"Counterexamples changed at {directory}.")
    history.add(batch.response_order, fresh=True)
    return len(batch.item_order)


def verify_replay() -> dict:
    history = through_exp15()
    judgments = sum(
        verify_round(REFERENCE / "rounds" / f"{round_number:02}", history)
        for round_number in range(1, 51)
    )
    if history.digest != read_json(REFERENCE / "final" / "frozen.json")["training_sha256"]:
        raise ValueError("Replaying all rounds did not reconstruct the final corpus.")
    return {"rounds": 50, "judgments": judgments}
