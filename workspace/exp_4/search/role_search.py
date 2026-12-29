import argparse
from datetime import time
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean

from llm_linguistics.data import write_json

from ..cycle import REPO, git
from ..grammar import Grammar
from ..probes.role_policy import ADJUNCT_DELETIONS, DATIVE_DELETIONS, ReducedRolePolicy
from .evaluation import Example, agreement, evaluate_candidates, load_calibration, measure


def score(
    dropped: tuple[str, ...], data: list[Example], baseline: list[bool], compiled: bool
) -> dict:
    grammar = ReducedRolePolicy(dropped)
    return {"dropped": dropped, **measure(grammar, data, baseline, compiled)}


def rank(row: dict) -> tuple:
    return -row["accuracy"], -len(row["dropped"]), row["signatures"], row["dropped"]


def choose_candidates(random: Random, depth: int, limit: int) -> list[tuple[str, ...]]:
    restrictions = tuple(
        name
        for name, (role, frames) in ADJUNCT_DELETIONS.items()
        if Grammar.adjunct_exclusions.get(role, set()) & frames
    )
    dative = tuple(
        name for name, frames in DATIVE_DELETIONS.items() if Grammar.dative_adjuncts.keys() & frames
    )
    settings = restrictions + dative
    result: list[tuple[str, ...]] = []
    for count in range(1, depth + 1):
        pool = list(combinations(settings, count))
        quota = min(len(pool), (limit - len(result)) // (depth - count + 1))
        result.extend(random.sample(pool, quota))
    random.shuffle(result)
    return result


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int, required=True)
    cli.add_argument("--through", required=True)
    cli.add_argument("--workers", type=int, default=2)
    cli.add_argument("--candidates", type=int, default=480)
    cli.add_argument("--max-drops", type=int, choices=range(1, 7), default=5)
    cli.add_argument("--screen-items", type=int, default=108)
    cli.add_argument("--full-candidates", type=int, default=72)
    cli.add_argument("--screen-until", type=time.fromisoformat)
    cli.add_argument("--until", type=time.fromisoformat)
    args = cli.parse_args()
    calibration = load_calibration(args.through, rounds_only=True, compiled=True)
    data = calibration.data
    random = Random(args.seed)
    sample = []
    for expected in (False, True):
        eligible = [
            index
            for index, (_, _, answers) in enumerate(data)
            if (mean(answers) >= 0.5) == expected
        ]
        sample.extend(random.sample(eligible, min(len(eligible), args.screen_items // 2)))
    sample.sort()
    options = choose_candidates(random, args.max_drops, args.candidates)
    report = {
        "revision": git("rev-parse", "HEAD"),
        "seed": args.seed,
        "runs": [p.relative_to(REPO).as_posix() for p in calibration.paths],
        "segmentable_items": len(data),
        "screen_items": len(sample),
        "planned_candidates": len(options),
        "baseline_accuracy": agreement(data, calibration.baseline),
        "baseline_signatures": calibration.signatures,
    }

    def choose_finalists(rows: list[dict]) -> list[tuple[str, ...]]:
        finalists = []
        for count in range(1, args.max_drops + 1):
            pool_at_depth = [row for row in rows if len(row["dropped"]) == count]
            quota = args.full_candidates // args.max_drops
            finalists.extend(row["dropped"] for row in sorted(pool_at_depth, key=rank)[:quota])
        random.shuffle(finalists)
        return finalists

    screened, full = evaluate_candidates(
        args.output,
        options,
        calibration,
        sample,
        score,
        choose_finalists=choose_finalists,
        workers=args.workers,
        screen_until=args.screen_until,
        until=args.until,
        compiled=True,
    )
    write_json(args.output, report | {"screen": screened, "calibration": sorted(full, key=rank)})


if __name__ == "__main__":
    main()
