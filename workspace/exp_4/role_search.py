import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import time
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean

from llm_linguistics.collection import pending
from llm_linguistics.data import Run, write_json

from .compiled_audit import simplify
from .cycle import REPO, git, run_paths
from .frame_ablation import examples
from .frame_search import Example, score_batchwise
from .grammar import MOTION, Grammar

ADJUNCT_DELETIONS = {
    "stative_te_link": ("LINK_TE", {"J"}),
    "arrival_nonverbal_link": ("LINK_NONVERBAL", {"G"}),
    "arrival_location": ("LOC", {"G"}),
    "motion_recipient_goal": ("GOAL_RECIP", set(MOTION)),
    "disembarking_vehicle_goal": ("GOAL_VEHICLE", {"D"}),
}
DATIVE_DELETIONS = {
    "stative_dative": {"J"},
    "reciprocal_dative": {"R"},
    "traversal_dative": {"W"},
    "learning_dative": {"K"},
    "cognitive_dative": {"C"},
    "wish_dative": {"B", "BI"},
    "ease_dative": {"F"},
    "transfer_dative": {"X"},
    "resultative_dative": {"RES"},
}


class ReducedRolePolicy(Grammar):
    def __init__(self, dropped: tuple[str, ...]) -> None:
        self.adjunct_exclusions = {
            role: set(frames) for role, frames in Grammar.adjunct_exclusions.items()
        }
        self.dative_adjuncts = dict(Grammar.dative_adjuncts)
        for setting in dropped:
            if setting in ADJUNCT_DELETIONS:
                role, frames = ADJUNCT_DELETIONS[setting]
                self.adjunct_exclusions[role].difference_update(frames)
            else:
                for frame in DATIVE_DELETIONS[setting]:
                    self.dative_adjuncts.pop(frame)
        super().__init__()


def agreement(data: list[Example], accepted: list[bool]) -> float:
    return mean(
        mean(prediction == answer for answer in observed)
        for (_, _, observed), prediction in zip(data, accepted, strict=True)
    )


def score(
    dropped: tuple[str, ...], data: list[Example], baseline: list[bool], compiled: bool
) -> dict:
    grammar = ReducedRolePolicy(dropped)
    if compiled:
        simplify(grammar)
    accepted = [grammar.accepts(sentence) for _, sentence, _ in data]
    return {
        "dropped": dropped,
        "signatures": len(grammar._argument_table),
        "accuracy": agreement(data, accepted),
        "changed": sum(before != after for before, after in zip(baseline, accepted, strict=True)),
    }


def rank(row: dict) -> tuple:
    return -row["accuracy"], -len(row["dropped"]), row["signatures"], row["dropped"]


def choose_candidates(random: Random, depth: int, limit: int) -> list[tuple[str, ...]]:
    settings = tuple(ADJUNCT_DELETIONS) + tuple(DATIVE_DELETIONS)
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
    paths = [
        path
        for path in run_paths()
        if path.parent.name == "rounds"
        and path.name <= args.through
        and not pending(path, Run.load(path))
    ]
    grammar = Grammar()
    data = [example for example in examples(paths) if grammar.segmentable(example[1])]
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
    simplify(grammar)
    baseline = [grammar.accepts(sentence) for _, sentence, _ in data]
    options = choose_candidates(random, args.max_drops, args.candidates)
    report = {
        "revision": git("rev-parse", "HEAD"),
        "seed": args.seed,
        "runs": [p.relative_to(REPO).as_posix() for p in paths],
        "segmentable_items": len(data),
        "screen_items": len(sample),
        "planned_candidates": len(options),
        "baseline_accuracy": agreement(data, baseline),
        "baseline_signatures": len(grammar._argument_table),
    }
    with (
        args.output.with_suffix(".jsonl").open("x", encoding="utf-8") as trace,
        ProcessPoolExecutor(args.workers) as pool,
    ):
        screened = score_batchwise(
            pool,
            options,
            [data[i] for i in sample],
            [baseline[i] for i in sample],
            args.workers,
            args.screen_until,
            trace,
            "screen",
            True,
            score,
        )
        # Retain representatives at every tested level of simplification.
        finalists = []
        for count in range(1, args.max_drops + 1):
            pool_at_depth = [row for row in screened if len(row["dropped"]) == count]
            quota = args.full_candidates // args.max_drops
            finalists.extend(row["dropped"] for row in sorted(pool_at_depth, key=rank)[:quota])
        random.shuffle(finalists)
        full = score_batchwise(
            pool,
            finalists,
            data,
            baseline,
            args.workers,
            args.until,
            trace,
            "calibration",
            True,
            score,
        )
    write_json(args.output, report | {"screen": screened, "calibration": sorted(full, key=rank)})


if __name__ == "__main__":
    main()
