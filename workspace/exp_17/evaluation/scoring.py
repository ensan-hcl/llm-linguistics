from collections.abc import Sequence
from dataclasses import dataclass
from math import fsum, log2

from llm_linguistics.mdl import Example, predict

from ..experiment.observations import Batch, Counts
from .archive import digest, repair_keys, replace_repairs, with_test_repairs


@dataclass(frozen=True)
class TrainingCost:
    theory_bytes: int
    mixed_bits: float

    @property
    def mdl_bytes(self) -> float:
        return round(self.theory_bytes + self.mixed_bits / 8, 6)


def examples_for(batch: Batch) -> list[Example]:
    return [("text", row.text) for row in batch.item_order]


def score_training(archive: bytes, counts: Counts) -> TrainingCost:
    outputs = predict(archive, [("text", text) for text in counts])
    return training_cost(len(archive), counts, outputs)


def training_cost(theory_bytes: int, counts: Counts, outputs: Sequence[bool]) -> TrainingCost:
    residual = []
    for (text, votes), output in zip(counts.items(), outputs, strict=True):
        if type(output) is not bool or not votes[output]:
            raise ValueError(f"The candidate misses an observed judgment for {text!r}.")
        if len(votes) == 2:
            residual.append(-log2(votes[output] / votes.total()))
    return TrainingCost(theory_bytes, fsum(residual))


def fit_repairs(archive: bytes, counts: Counts) -> tuple[bytes, TrainingCost, set[str]]:
    base = replace_repairs(archive, set())
    outputs = predict(base, [("text", text) for text in counts])
    repairs = {
        text
        for (text, votes), output in zip(counts.items(), outputs, strict=True)
        if len(votes) == 1 and not votes[output]
    }
    fitted = replace_repairs(base, repairs)
    if repair_keys(fitted) != repairs:
        raise ValueError("The archive changed the exact repair keys.")
    return fitted, score_training(fitted, counts), repairs


def score_batch(
    theory: bytes, batch: Batch, forecasts: Sequence[bool], training_mdl_bytes: float
) -> dict:
    expected = [row.answer for row in batch.item_order]
    exceptions = [
        row.text
        for row, forecast in zip(batch.item_order, forecasts, strict=True)
        if forecast != row.answer
    ]
    patched = with_test_repairs(theory, exceptions)
    if predict(patched, examples_for(batch)) != expected:
        raise ValueError("The executable test repairs did not restore the batch judgments.")
    extra_bytes = len(patched) - len(theory)
    return {
        "correct": len(expected) - len(exceptions),
        "test_repair_bytes": extra_bytes,
        "mdl_bytes": round(training_mdl_bytes + extra_bytes, 6),
        "patched_sha256": digest(patched),
    }
