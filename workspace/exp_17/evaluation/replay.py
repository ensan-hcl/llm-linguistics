from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.data import read_json
from llm_linguistics.mdl import predict

from ..analysis.errors import errors_in
from ..experiment.observations import WORKSPACE, Batch, History, through_exp15, through_exp16
from .archive import digest, encode_repairs, pack_model, replace_member
from .scoring import examples_for, score_batch, score_training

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
    with ZipFile(BytesIO(previous)) as old, ZipFile(BytesIO(current)) as new:
        if old.read(OLD_FLIPS) != new.read(NEW_FLIPS):
            raise ValueError("The copied literal repairs differ from exp16.")
    return (
        replace_member(previous, OLD_FLIPS, empty),
        replace_member(current, NEW_FLIPS, empty),
    )


def verify_model(probes: list[str]) -> dict:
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
    for name, (left, right) in layers.items():
        old_answers = predict(left, corpus)
        new_answers = predict(right, corpus)
        for (_, text), expected, actual in zip(corpus, old_answers, new_answers, strict=True):
            if expected != actual:
                raise ValueError(f"Changed {name} prediction for {text!r}: {expected} -> {actual}.")
    previous_cost = score_training(previous, history.counts)
    current_cost = score_training(current, history.counts)
    if previous_cost.mdl_bytes != final["model"]["training_mdl_bytes"]:
        raise ValueError("The reference training MDL changed.")
    return {
        "training_texts": history.size[0],
        "training_judgments": history.size[1],
        "extra_probes": len(corpus) - history.size[0],
        "matching_layers": list(layers),
        "reference_mdl_bytes": previous_cost.mdl_bytes,
        "refactored_mdl_bytes": current_cost.mdl_bytes,
        "refactored_zip_bytes": current_cost.theory_bytes,
        "refactored_sha256": digest(current),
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
