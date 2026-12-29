import argparse
from datetime import time
from itertools import combinations
from pathlib import Path
from random import Random

from llm_linguistics.data import read_json, write_json

from .cycle import REPO, git
from .grammar import FRAMES, MOTION, TRANSITIVE, Grammar
from .probes.frame_merge import MergedArguments
from .search.evaluation import Example, agreement, evaluate_candidates, load_calibration, measure

Alias = tuple[tuple[str, str], ...]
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
    return {"aliases": aliases, **measure(grammar, data, baseline, compiled)}


def rank(row: dict) -> tuple:
    return -row["accuracy"], row["signatures"], row["aliases"]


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

    calibration = load_calibration(args.through, after=args.after, compiled=args.compiled)
    data = calibration.data
    random = Random(args.seed)
    sample = sorted(random.sample(range(len(data)), min(args.screen_items, len(data))))
    shortlist = read_json(args.shortlist) if args.shortlist else None
    proposals = (
        [tuple(tuple(pair) for pair in row["aliases"]) for row in shortlist["candidates"]]
        if shortlist is not None
        else candidates(Grammar(), args.max_merges, args.candidates, random)
    )
    report = {
        "revision": revision,
        "seed": args.seed,
        "runs": [path.relative_to(REPO).as_posix() for path in calibration.paths],
        "segmentable_items": len(data),
        "screen_items": len(sample) if shortlist is None else 0,
        "planned_candidates": len(proposals),
        "compiled": args.compiled,
        "baseline_signatures": calibration.signatures,
        "baseline_accuracy": agreement(data, calibration.baseline),
    }
    if shortlist is not None:
        report["shortlist"] = shortlist
    print(
        "screening" if shortlist is None else "calibrating shortlist",
        len(proposals),
        "variants on",
        len(sample) if shortlist is None else len(data),
        "out of",
        len(data),
        "items",
        flush=True,
    )

    def choose_finalists(rows: list[dict]) -> list[Alias]:
        return [record["aliases"] for record in sorted(rows, key=rank)[: args.full_candidates]]

    screening, evaluated = evaluate_candidates(
        args.output,
        proposals,
        calibration,
        sample,
        score,
        choose_finalists=choose_finalists if shortlist is None else None,
        workers=args.workers,
        screen_until=args.screen_until,
        until=args.until,
        compiled=args.compiled,
    )
    write_json(
        args.output, report | {"screen": screening, "calibration": sorted(evaluated, key=rank)}
    )


if __name__ == "__main__":
    main()
