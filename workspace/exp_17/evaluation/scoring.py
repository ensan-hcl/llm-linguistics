from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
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


@dataclass(frozen=True)
class Counterexample:
    language: str
    text: str
    phenomenon: str
    expected: bool


def errors_in(batch: Batch, forecasts: Sequence[bool]) -> list[Counterexample]:
    return [
        Counterexample(row.language, row.text, row.item.condition, row.answer)
        for row, forecast in zip(batch.item_order, forecasts, strict=True)
        if row.answer != forecast
    ]


def describe_errors(errors: list[Counterexample]) -> dict:
    return {
        "false_accepts": sum(not error.expected for error in errors),
        "false_rejects": sum(error.expected for error in errors),
        "by_language": dict(Counter(error.language for error in errors)),
        "by_phenomenon": dict(Counter(error.phenomenon or "unspecified" for error in errors)),
        "examples": [asdict(error) for error in errors],
    }


def compare_forecasts(batch: Batch, reference: Sequence[bool], candidate: Sequence[bool]) -> dict:
    before, after = set(errors_in(batch, reference)), set(errors_in(batch, candidate))
    return {
        "fixed": [asdict(error) for error in sorted(before - after, key=lambda row: row.text)],
        "introduced": [asdict(error) for error in sorted(after - before, key=lambda row: row.text)],
    }


def consensus_errors(
    corpus: Sequence[Example], answers: Sequence[bool], counts: Counts
) -> set[str]:
    return {
        text
        for (_, text), answer in zip(corpus, answers, strict=True)
        if text in counts and len(counts[text]) == 1 and not counts[text][answer]
    }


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
    corpus = [("text", text) for text in counts]
    repairs = consensus_errors(corpus, predict(base, corpus), counts)
    fitted = replace_repairs(base, repairs)
    if repair_keys(fitted) != repairs:
        raise ValueError("The archive changed the exact repair keys.")
    return fitted, score_training(fitted, counts), repairs


def score_batch(
    theory: bytes, batch: Batch, forecasts: Sequence[bool], training_mdl_bytes: float
) -> dict:
    expected = [row.answer for row in batch.item_order]
    exceptions = [error.text for error in errors_in(batch, forecasts)]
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
