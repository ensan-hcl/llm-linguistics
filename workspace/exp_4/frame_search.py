import argparse
import json
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, time
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean
from typing import TextIO
from zoneinfo import ZoneInfo

from llm_linguistics.collection import pending
from llm_linguistics.data import Run, read_json, write_json

from .compiled_audit import simplify
from .cycle import REPO, git, run_paths
from .frame_ablation import MergedArguments, examples
from .grammar import FRAMES, MOTION, TRANSITIVE, Grammar

Alias = tuple[tuple[str, str], ...]
Example = tuple[str, str, list[bool]]
ZONES = (TRANSITIVE, MOTION, ("I", "C", "E", "L", "R", "F", "A", "J"), ("B", "BI"))


def candidates(grammar: Grammar, max_merges: int, limit: int, random: Random) -> list[Alias]:
    states = {name: signature for signature, name in grammar._argument_table.items()}
    profiles = {frame: states[grammar._arguments(frame, "pos")] for frame in FRAMES}
    singles = []
    for zone in ZONES:
        for left, right in combinations(zone, 2):
            a, b = profiles[left], profiles[right]
            difference = len(set(a[3]) ^ set(b[3])) + sum(
                x != y for i, (x, y) in enumerate(zip(a, b, strict=True)) if i != 3
            )
            if 0 < difference <= 2:
                singles.extend(((left, right), (right, left)))
    proposed: list[Alias] = [(pair,) for pair in singles]
    last_depth = min(max_merges, len(singles))
    for count in range(2, last_depth + 1):
        quota = max(0, (limit - len(proposed)) // (last_depth - count + 1))
        sampled: set[Alias] = set()
        for _ in range(quota * 50):
            pairs = tuple(sorted(random.sample(singles, count)))
            sources = {first for first, _ in pairs}
            if (
                len(sources) != count
                or sources & {second for _, second in pairs}
                or pairs in sampled
            ):
                continue
            sampled.add(pairs)
            proposed.append(pairs)
            if len(sampled) == quota:
                break
    return proposed[:limit]


def score(aliases: Alias, data: list[Example], baseline: list[bool], compiled: bool) -> dict:
    grammar = MergedArguments(dict(aliases))
    if compiled:
        simplify(grammar)
    predictions = [grammar.accepts(sentence) for _, sentence, _ in data]
    return {
        "aliases": aliases,
        "signatures": len(grammar._argument_table),
        "accuracy": mean(
            mean(prediction == answer for answer in answers)
            for (_, _, answers), prediction in zip(data, predictions, strict=True)
        ),
        "changed": sum(
            before != after for before, after in zip(baseline, predictions, strict=True)
        ),
    }


def rank(row: dict) -> tuple:
    return -row["accuracy"], row["signatures"], row["aliases"]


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


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int, default=2026122910)
    cli.add_argument("--workers", type=int, default=3)
    cli.add_argument("--candidates", type=int, default=160)
    cli.add_argument("--max-merges", type=int, choices=range(1, 7), default=2)
    cli.add_argument("--screen-items", type=int, default=72)
    cli.add_argument("--full-candidates", type=int, default=24)
    cli.add_argument("--through", default="round_008")
    cli.add_argument("--after")
    cli.add_argument("--shortlist", type=Path)
    cli.add_argument("--until", type=time.fromisoformat)
    cli.add_argument("--screen-until", type=time.fromisoformat)
    cli.add_argument("--compiled", action="store_true")
    args = cli.parse_args()
    revision = git("rev-parse", "HEAD")

    def in_fold(path: Path) -> bool:
        if path.parent.name == "rounds":
            return (args.after is None or args.after < path.name) and path.name <= args.through
        return args.after is None

    paths = [path for path in run_paths() if in_fold(path) and not pending(path, Run.load(path))]
    grammar = Grammar()
    data = [example for example in examples(paths) if grammar.segmentable(example[1])]
    random = Random(args.seed)
    sample = sorted(random.sample(range(len(data)), min(args.screen_items, len(data))))
    short = [data[index] for index in sample]
    if args.compiled:
        simplify(grammar)
    baseline = [grammar.accepts(sentence) for _, sentence, _ in data]
    shortlist = read_json(args.shortlist) if args.shortlist else None
    proposals = (
        [tuple(tuple(pair) for pair in row["aliases"]) for row in shortlist["candidates"]]
        if shortlist is not None
        else candidates(grammar, args.max_merges, args.candidates, random)
    )
    report = {
        "revision": revision,
        "seed": args.seed,
        "runs": [path.relative_to(REPO).as_posix() for path in paths],
        "segmentable_items": len(data),
        "screen_items": len(short) if shortlist is None else 0,
        "planned_candidates": len(proposals),
        "compiled": args.compiled,
        "baseline_signatures": len(grammar._argument_table),
        "baseline_accuracy": mean(
            mean(value == answer for answer in observation)
            for (_, _, observation), value in zip(data, baseline, strict=True)
        ),
    }
    if shortlist is not None:
        report["shortlist"] = shortlist
    print(
        "screening" if shortlist is None else "calibrating shortlist",
        len(proposals),
        "variants on",
        len(short) if shortlist is None else len(data),
        "out of",
        len(data),
        "items",
        flush=True,
    )
    trace = args.output.with_suffix(".jsonl")
    with trace.open("x", encoding="utf-8") as journal, ProcessPoolExecutor(args.workers) as pool:
        screening = []
        finalists = proposals
        if shortlist is None:
            screening = score_batchwise(
                pool,
                proposals,
                short,
                [baseline[i] for i in sample],
                args.workers,
                args.screen_until or args.until,
                journal,
                "screen",
                args.compiled,
                score,
            )
            finalists = [
                record["aliases"] for record in sorted(screening, key=rank)[: args.full_candidates]
            ]
        evaluated = score_batchwise(
            pool,
            finalists,
            data,
            baseline,
            args.workers,
            args.until,
            journal,
            "calibration",
            args.compiled,
            score,
        )
    write_json(
        args.output, report | {"screen": screening, "calibration": sorted(evaluated, key=rank)}
    )


if __name__ == "__main__":
    main()
