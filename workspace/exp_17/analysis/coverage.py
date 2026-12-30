from collections import defaultdict
from typing import TypedDict

from llm_linguistics.data import read_json
from llm_linguistics.mdl import predict

from ..evaluation.archive import pack_model
from ..evaluation.replay import (
    REFERENCE,
    consensus_errors,
    reference_archive,
    structural_archive,
    without_repairs,
)
from ..experiment.observations import through_exp16


class ConditionCoverage(TypedDict):
    language: str
    condition: str
    texts: int
    reference_errors: int
    candidate_errors: int
    fixed: int
    introduced: int


def compare_coverage(*, structural: bool = False) -> dict:
    history = through_exp16(include_conditions=True)
    final = read_json(REFERENCE / "final" / "frozen.json")
    if history.digest != final["training_sha256"] or history.conditions is None:
        raise ValueError("The annotated training corpus does not match the exp16 checkpoint.")
    reference, candidate = without_repairs(reference_archive(final["model"]), pack_model())
    if structural:
        reference = structural_archive(reference)
        candidate = structural_archive(candidate)

    examples = [("text", text) for text in history.counts]
    old = consensus_errors(examples, predict(reference, examples), history.counts)
    new = consensus_errors(examples, predict(candidate, examples), history.counts)
    grouped: dict[tuple[str, str], set[str]] = defaultdict(set)
    for text, conditions in history.conditions.items():
        if len(history.counts[text]) == 1:
            for condition in conditions:
                grouped[condition].add(text)

    coverage: list[ConditionCoverage] = []
    for (language, condition), texts in grouped.items():
        before, after = texts & old, texts & new
        coverage.append(
            {
                "language": language,
                "condition": condition,
                "texts": len(texts),
                "reference_errors": len(before),
                "candidate_errors": len(after),
                "fixed": len(before - after),
                "introduced": len(after - before),
            }
        )
    coverage.sort(key=lambda row: (-row["candidate_errors"], row["language"], row["condition"]))
    return {
        "corpus_sha256": history.digest,
        "layer": "structural" if structural else "surface_patterns",
        "reference_errors": len(old),
        "candidate_errors": len(new),
        "conditions": coverage,
    }
