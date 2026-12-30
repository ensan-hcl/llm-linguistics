from pathlib import Path

from ..experiment.observations import through_exp16
from ..model.text import is_japanese
from .archive import PACKAGE, Archives, bundle_package, digest, pack_model, repair_keys
from .lexicon_encoding import normalize_packing
from .scoring import TrainingCost, fit_repairs, score_training


def compare_candidates(
    theories: dict[str, bytes], output: Path | None = None, *, normalized: bool = False
) -> dict:
    history = through_exp16()
    baseline = pack_model()
    baseline_keys = repair_keys(baseline)
    storage = Archives(output) if output is not None else None

    def describe(archive: bytes, cost: TrainingCost, keys: set[str]) -> dict:
        japanese = sum(map(is_japanese, keys))
        packed = bundle_package(archive, PACKAGE)
        result = {
            "archive_sha256": storage.save(archive) if storage is not None else digest(archive),
            "mdl_bytes": cost.mdl_bytes,
            "bundled_mdl_bytes": score_training(packed, history.counts).mdl_bytes,
            "repair_keys": len(keys),
            "english_repairs": len(keys) - japanese,
            "japanese_repairs": japanese,
            "removed_repairs": len(baseline_keys - keys),
            "introduced_repairs": len(keys - baseline_keys),
        }
        if normalized:
            repacked = normalize_packing(packed, PACKAGE)
            result["normalized_mdl_bytes"] = score_training(repacked, history.counts).mdl_bytes
        return result

    scores = {
        "literal": describe(baseline, score_training(baseline, history.counts), baseline_keys)
    }
    for name, archive in theories.items():
        scores[name] = describe(*fit_repairs(archive, history.counts))
    return {"training_sha256": history.digest, "texts": history.size[0], "models": scores}
