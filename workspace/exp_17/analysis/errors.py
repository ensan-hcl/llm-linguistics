from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass

from ..experiment.observations import Batch
from ..model import Grammar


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


def compare_forecasts(batch: Batch, reference: Sequence[bool], candidate: Sequence[bool]) -> dict:
    before, after = set(errors_in(batch, reference)), set(errors_in(batch, candidate))
    return {
        "fixed": [asdict(error) for error in sorted(before - after, key=lambda row: row.text)],
        "introduced": [asdict(error) for error in sorted(after - before, key=lambda row: row.text)],
    }


def describe_errors(errors: list[Counterexample]) -> dict:
    return {
        "false_accepts": sum(not error.expected for error in errors),
        "false_rejects": sum(error.expected for error in errors),
        "by_language": dict(Counter(error.language for error in errors)),
        "by_phenomenon": dict(Counter(error.phenomenon or "unspecified" for error in errors)),
        "examples": [asdict(error) for error in errors],
    }


def inspect_sentence(grammar: Grammar, text: str) -> dict:
    structural = grammar.parse(text)
    features = grammar.base(text)
    literal = text in grammar.literal_repairs
    return {
        "text": text,
        "structural": structural,
        "with_surface_patterns": features,
        "literal_repair": literal,
        "prediction": features ^ literal,
    }
