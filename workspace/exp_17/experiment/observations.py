import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

from llm_linguistics.collection import DEFAULT_MODEL, load_responses
from llm_linguistics.data import Item, Run

WORKSPACE = Path(__file__).resolve().parents[2]
LANGUAGES = ("en", "ja")
Counts = dict[str, Counter[bool]]


@dataclass(frozen=True)
class Observation:
    language: str
    item: Item
    answer: bool
    source: str
    recorded_at: str

    @property
    def text(self) -> str:
        return self.item.sentence


@dataclass
class History:
    counts: Counts = field(default_factory=dict)
    sessions: set[str] = field(default_factory=set)
    conditions: dict[str, set[tuple[str, str]]] | None = None

    @property
    def digest(self) -> str:
        rows = [(text, counts[False], counts[True]) for text, counts in self.counts.items()]
        return sha256(
            json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        ).hexdigest()

    @property
    def size(self) -> tuple[int, int]:
        return len(self.counts), sum(counts.total() for counts in self.counts.values())

    def add(self, rows: Iterable[Observation], *, fresh: bool = False) -> None:
        observations = tuple(rows)
        sources = {row.source for row in observations}
        if fresh and (len(sources) != len(observations) or self.sessions & sources):
            raise ValueError("A singleton observation reused a Terra session.")
        self.sessions.update(sources)
        for row in observations:
            self.counts.setdefault(row.text, Counter())[row.answer] += 1
            if self.conditions is not None:
                key = row.language, row.item.condition
                self.conditions.setdefault(row.text, set()).add(key)


def read_run(directory: Path, *, singleton: bool = False) -> list[Observation]:
    run = Run.load(directory)
    responses = load_responses(directory, run)
    if len(responses) != len(run.requests):
        raise ValueError(f"Incomplete observations at {directory}.")
    if singleton and (run.model, run.effort, run.backend, run.repeats, run.batch_size) != (
        DEFAULT_MODEL,
        "low",
        "codex",
        1,
        1,
    ):
        raise ValueError(f"Unexpected singleton observation settings at {directory}.")
    items = {item.id: item for item in run.items}
    results = []
    for response in responses:
        if singleton and (response.audit != "codex_events" or len(response.answers) != 1):
            raise ValueError(f"Expected a tool-free single judgment at {directory}.")
        results.extend(
            Observation(
                run.language, items[identifier], answer, response.source_id, response.recorded_at
            )
            for identifier, answer in response.answers.items()
        )
    return results


@dataclass(frozen=True)
class Batch:
    response_order: tuple[Observation, ...]
    item_order: tuple[Observation, ...]

    @classmethod
    def load(cls, directory: Path, history: History) -> "Batch":
        responses = []
        items = []
        seen = set(history.counts)
        for language in LANGUAGES:
            path = directory / language
            run = Run.load(path)
            rows = read_run(path, singleton=True)
            if run.language != language or len(rows) != len(run.items):
                raise ValueError(f"Unexpected batch at {path}.")
            by_item = {row.item.id: row for row in rows}
            for item in run.items:
                if item.sentence in seen:
                    raise ValueError(f"Previously observed or repeated text: {item.sentence!r}")
                items.append(by_item[item.id])
                seen.add(item.sentence)
            responses.extend(rows)
        sources = {row.source for row in responses}
        if len(sources) != len(responses) or history.sessions & sources:
            raise ValueError("A singleton batch reused a Terra session.")
        return cls(tuple(responses), tuple(items))


def through_exp15(*, include_conditions: bool = False) -> History:
    history = History(conditions={} if include_conditions else None)
    for experiment in range(1, 10):
        for manifest in sorted((WORKSPACE / f"exp_{experiment}").rglob("manifest.json")):
            history.add(read_run(manifest.parent))
    if history.size != (5247, 6199):
        raise ValueError("The original corpus does not match the exp16 starting observations.")
    gate = WORKSPACE / "benchmarks" / "diagnostic_gate" / "runs"
    for manifest in sorted(gate.rglob("manifest.json")):
        history.add(read_run(manifest.parent))
    for manifest in sorted((WORKSPACE / "exp_15" / "rounds").rglob("manifest.json")):
        history.add(read_run(manifest.parent, singleton=True), fresh=True)
    if history.size != (10367, 11559):
        raise ValueError("The exp15 corpus does not match the reference observations.")
    return history


def through_exp16(*, include_conditions: bool = False) -> History:
    history = through_exp15(include_conditions=include_conditions)
    for number in range(1, 51):
        directory = WORKSPACE / "exp_16" / "rounds" / f"{number:02}"
        history.add(Batch.load(directory, history).response_order, fresh=True)
    if history.size != (15367, 16559):
        raise ValueError("The exp16 corpus does not match the reference observations.")
    return history
