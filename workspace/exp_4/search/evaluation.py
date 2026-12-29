import json
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import datetime, time
from pathlib import Path
from statistics import mean
from typing import TextIO
from zoneinfo import ZoneInfo

from llm_linguistics.collection import load_responses, pending
from llm_linguistics.data import Run

from ..analysis.compiled_audit import simplify
from ..cycle import REPO, run_paths
from ..grammar import Grammar

Example = tuple[str, str, list[bool]]


def examples(paths: list[Path]) -> list[tuple[str, str, list[bool]]]:
    data = []
    for path in paths:
        run = Run.load(path)
        if pending(path, run):
            raise ValueError(f"Incomplete calibration run: {path}")
        responses = load_responses(path, run)
        label = path.relative_to(REPO).as_posix()
        data.extend(
            (label, item.sentence, [r.answers[item.id] for r in responses if item.id in r.answers])
            for item in run.items
        )
    return data


@dataclass
class Calibration:
    paths: list[Path]
    data: list[Example]
    baseline: list[bool]
    signatures: int


def load_calibration(
    through: str, *, after: str | None = None, rounds_only: bool = False, compiled: bool
) -> Calibration:
    def in_fold(path: Path) -> bool:
        if path.parent.name == "rounds":
            return (after is None or after < path.name) and path.name <= through
        return after is None and not rounds_only and path.name != "jcola_holdout"

    paths = [path for path in run_paths() if in_fold(path) and not pending(path, Run.load(path))]
    grammar = Grammar()
    data = [example for example in examples(paths) if grammar.segmentable(example[1])]
    if not data:
        raise ValueError("There are no covered items in the calibration fold.")
    if compiled:
        simplify(grammar)
    baseline = [grammar.accepts(sentence) for _, sentence, _ in data]
    return Calibration(paths, data, baseline, len(grammar._argument_table))


def agreement(data: list[Example], accepted: list[bool]) -> float:
    return mean(
        mean(prediction == answer for answer in observed)
        for (_, _, observed), prediction in zip(data, accepted, strict=True)
    )


def measure(grammar: Grammar, data: list[Example], baseline: list[bool], compiled: bool) -> dict:
    if compiled:
        simplify(grammar)
    predictions = [grammar.accepts(sentence) for _, sentence, _ in data]
    return {
        "signatures": len(grammar._argument_table),
        "accuracy": agreement(data, predictions),
        "changed": sum(
            before != after for before, after in zip(baseline, predictions, strict=True)
        ),
    }


def score_batchwise[Plan](
    pool: ProcessPoolExecutor,
    plans: Sequence[Plan],
    data: list[Example],
    baseline: list[bool],
    workers: int,
    deadline: time | None,
    journal: TextIO,
    phase: str,
    compiled: bool,
    scorer: Callable[[Plan, list[Example], list[bool], bool], dict],
) -> list[dict]:
    rows = []
    for offset in range(0, len(plans), workers):
        if deadline is not None and datetime.now(ZoneInfo("Asia/Tokyo")).time() >= deadline:
            break
        batch = [
            pool.submit(scorer, plan, data, baseline, compiled)
            for plan in plans[offset : offset + workers]
        ]
        for future in batch:
            row = future.result()
            rows.append(row)
            journal.write(json.dumps({"phase": phase, **row}, ensure_ascii=False) + "\n")
            journal.flush()
        if len(rows) % (workers * 4) == 0 or len(rows) == len(plans):
            print(phase, len(rows), len(plans), flush=True)
    return rows


def evaluate_candidates[Plan](
    output: Path,
    proposals: list[Plan],
    calibration: Calibration,
    sample: list[int],
    scorer: Callable[[Plan, list[Example], list[bool], bool], dict],
    *,
    choose_finalists: Callable[[list[dict]], list[Plan]] | None,
    workers: int,
    screen_until: time | None,
    until: time | None,
    compiled: bool,
) -> tuple[list[dict], list[dict]]:
    screening = []
    finalists = proposals
    with (
        output.with_suffix(".jsonl").open("x", encoding="utf-8") as journal,
        ProcessPoolExecutor(workers) as pool,
    ):
        if choose_finalists is not None:
            screening = score_batchwise(
                pool,
                proposals,
                [calibration.data[i] for i in sample],
                [calibration.baseline[i] for i in sample],
                workers,
                screen_until or until,
                journal,
                "screen",
                compiled,
                scorer,
            )
            finalists = choose_finalists(screening)
        full = score_batchwise(
            pool,
            finalists,
            calibration.data,
            calibration.baseline,
            workers,
            until,
            journal,
            "calibration",
            compiled,
            scorer,
        )
    return screening, full
