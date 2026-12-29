import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, time
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean
from zoneinfo import ZoneInfo

from llm_linguistics.collection import pending
from llm_linguistics.data import Run, write_json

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
    for count in range(2, max_merges + 1):
        combinations_ = [
            pairs
            for pairs in combinations(singles, count)
            if len({first for first, _ in pairs}) == count
            and not {first for first, _ in pairs} & {second for _, second in pairs}
        ]
        random.shuffle(combinations_)
        proposed.extend(combinations_[: max(0, limit - len(proposed))])
        if len(proposed) >= limit:
            break
    return proposed[:limit]


def score(aliases: Alias, data: list[Example], baseline: list[bool]) -> dict:
    grammar = MergedArguments(dict(aliases))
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


def score_batchwise(pool, aliases, data, baseline, workers, deadline, journal, phase) -> list[dict]:
    rows = []
    for offset in range(0, len(aliases), workers):
        if deadline is not None and datetime.now(ZoneInfo("Asia/Tokyo")).time() >= deadline:
            break
        batch = [
            pool.submit(score, alias, data, baseline)
            for alias in aliases[offset : offset + workers]
        ]
        for future in batch:
            row = future.result()
            rows.append(row)
            journal.write(json.dumps({"phase": phase, **row}, ensure_ascii=False) + "\n")
            journal.flush()
        if len(rows) % (workers * 4) == 0 or len(rows) == len(aliases):
            print(phase, len(rows), len(aliases), flush=True)
    return rows


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int, default=2026122910)
    cli.add_argument("--workers", type=int, default=3)
    cli.add_argument("--candidates", type=int, default=160)
    cli.add_argument("--max-merges", type=int, choices=(1, 2, 3), default=2)
    cli.add_argument("--screen-items", type=int, default=72)
    cli.add_argument("--full-candidates", type=int, default=24)
    cli.add_argument("--through", default="round_008")
    cli.add_argument("--until", type=time.fromisoformat)
    args = cli.parse_args()
    paths = [
        path
        for path in run_paths()
        if (path.parent.name != "rounds" or path.name <= args.through)
        and not pending(path, Run.load(path))
    ]
    grammar = Grammar()
    data = [example for example in examples(paths) if grammar.segmentable(example[1])]
    random = Random(args.seed)
    sample = sorted(random.sample(range(len(data)), min(args.screen_items, len(data))))
    short = [data[index] for index in sample]
    baseline = [grammar.accepts(sentence) for _, sentence, _ in data]
    proposals = candidates(grammar, args.max_merges, args.candidates, random)
    report = {
        "revision": git("rev-parse", "HEAD"),
        "seed": args.seed,
        "runs": [path.relative_to(REPO).as_posix() for path in paths],
        "segmentable_items": len(data),
        "screen_items": len(short),
        "planned_candidates": len(proposals),
        "baseline_signatures": len(grammar._argument_table),
        "baseline_accuracy": mean(
            mean(value == answer for answer in observation)
            for (_, _, observation), value in zip(data, baseline, strict=True)
        ),
    }
    trace = args.output.with_suffix(".jsonl")
    with trace.open("x", encoding="utf-8") as journal, ProcessPoolExecutor(args.workers) as pool:
        screening = score_batchwise(
            pool,
            proposals,
            short,
            [baseline[i] for i in sample],
            args.workers,
            args.until,
            journal,
            "screen",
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
        )
    write_json(
        args.output, report | {"screen": screening, "calibration": sorted(evaluated, key=rank)}
    )


if __name__ == "__main__":
    main()
