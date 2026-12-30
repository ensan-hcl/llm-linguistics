from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.data import read_json
from llm_linguistics.mdl import predict

from ..analysis.errors import errors_in
from ..experiment.observations import (
    WORKSPACE,
    Batch,
    Counts,
    History,
    through_exp15,
    through_exp16,
)
from .archive import (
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
from .scoring import examples_for, score_batch, score_training, training_cost

REFERENCE = WORKSPACE / "exp_16"
OLD_FLIPS = "exp14/flips.bin"
NEW_FLIPS = "exp17_model/flips.bin"


def reference_archive(metadata: dict) -> bytes:
    checksum = metadata["archive_sha256"]
    archive = (REFERENCE / "models" / f"{checksum}.zip").read_bytes()
    if digest(archive) != checksum:
        raise ValueError(f"Invalid reference archive: {checksum}.")
    return archive


def structural_archive(archive: bytes) -> bytes:
    with ZipFile(BytesIO(archive)) as source:
        (patterns,) = [name for name in source.namelist() if name.endswith("/patterns.json")]
    return replace_member(archive, patterns, b"[]")


def without_repairs(previous: bytes, current: bytes) -> tuple[bytes, bytes]:
    empty = encode_repairs(())
    return (
        replace_member(previous, OLD_FLIPS, empty),
        replace_member(current, NEW_FLIPS, empty),
    )


def verify_model(probes: list[str], *, require_equivalence: bool = False) -> dict:
    history = through_exp16()
    final = read_json(REFERENCE / "final" / "frozen.json")
    if history.digest != final["training_sha256"]:
        raise ValueError("The training data changed since exp16 was frozen.")
    previous = reference_archive(final["model"])
    current = pack_model()
    corpus = [("text", text) for text in dict.fromkeys([*history.counts, *probes])]
    old_base, new_base = without_repairs(previous, current)
    layers = {
        "structural": (structural_archive(old_base), structural_archive(new_base)),
        "surface_patterns": (old_base, new_base),
        "executable": (previous, current),
    }
    comparisons = {}
    for name, (left, right) in layers.items():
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
    previous_cost = score_training(previous, history.counts)
    current_cost = score_training(current, history.counts)
    if previous_cost.mdl_bytes != final["model"]["training_mdl_bytes"]:
        raise ValueError("The reference training MDL changed.")
    return {
        "training_texts": history.size[0],
        "training_judgments": history.size[1],
        "extra_probes": len(corpus) - history.size[0],
        "layers": comparisons,
        "reference_mdl_bytes": previous_cost.mdl_bytes,
        "refactored_mdl_bytes": current_cost.mdl_bytes,
        "refactored_zip_bytes": current_cost.theory_bytes,
        "reference_repair_keys": final["model"]["literal_keys"],
        "refactored_repair_keys": len(repair_keys(current)),
        "refactored_sha256": digest(current),
    }


def compare_packing(repertoire: Repertoire | None = None) -> dict:
    history = through_exp16()
    final = read_json(REFERENCE / "final" / "frozen.json")
    if history.digest != final["training_sha256"]:
        raise ValueError("The training data changed since exp16 was frozen.")
    examples = [("text", text) for text in history.counts]
    vocabulary = surface_vocabulary(history.counts) if repertoire is not None else set()
    results = {}
    for name, archive, package in (
        ("exp16", reference_archive(final["model"]), OLD_FLIPS.split("/")[0]),
        ("exp17", pack_model(), PACKAGE),
    ):
        expected = predict(archive, examples)
        if repertoire is not None:
            archive = scope_archive(archive, package, vocabulary, repertoire)
            if predict(archive, examples) != expected:
                raise ValueError(f"Changing the lexical repertoire changed a prediction of {name}.")
        bundled = bundle_package(archive, package)
        normalized = normalize_packing(bundled, package)
        sizes = {
            "per_file_mdl_bytes": training_cost(len(archive), history.counts, expected).mdl_bytes
        }
        for scheme, repacked in (
            ("bundled_mdl_bytes", bundled),
            ("normalized_mdl_bytes", normalized),
        ):
            outputs = predict(repacked, examples)
            if outputs != expected:
                raise ValueError(f"Repacking changed a prediction of {name}.")
            sizes[scheme] = training_cost(len(repacked), history.counts, outputs).mdl_bytes
        results[name] = sizes
    return results


def consensus_errors(
    corpus: list[tuple[str, str]], answers: list[bool], counts: Counts
) -> set[str]:
    return {
        text
        for (_, text), answer in zip(corpus, answers, strict=True)
        if text in counts and len(counts[text]) == 1 and not counts[text][answer]
    }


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
