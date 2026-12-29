import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from llm_linguistics.collection import pending
from llm_linguistics.data import Run, read_json, write_json
from workspace.exp_3.cycle import size_proxies

from ..cycle import REPO, git, run_paths
from ..datasets.fixed_lexicon import models
from ..grammar import Grammar
from ..search.evaluation import examples
from .compiled_audit import simplify

INVENTORY = Path("workspace/exp_4/diagnostics/lexical_coverage/jcola_fixed_inventory.json")


def measure(
    path: Path, typed: Grammar, unrestricted: Grammar, *, simplify_rules: bool = True
) -> dict:
    if simplify_rules:
        simplify(typed)
        simplify(unrestricted)
    totals = {
        "items": 0,
        "shared_coverage": 0,
        "typed_coverage": 0,
        "unrestricted_coverage": 0,
        "judgments": 0,
        "typed_correct": 0,
        "unrestricted_correct": 0,
        "typed_wins": 0,
        "unrestricted_wins": 0,
    }
    changes = []
    for _, sentence, judgments in examples([path]):
        typed_prediction = typed.accepts(sentence)
        unrestricted_prediction = unrestricted.accepts(sentence)
        typed_coverage = typed.segmentable(sentence)
        unrestricted_coverage = unrestricted.segmentable(sentence)
        totals["items"] += 1
        totals["judgments"] += len(judgments)
        totals["typed_coverage"] += typed_coverage
        totals["unrestricted_coverage"] += unrestricted_coverage
        totals["shared_coverage"] += typed_coverage and unrestricted_coverage
        typed_correct = sum(typed_prediction == judgment for judgment in judgments)
        unrestricted_correct = sum(unrestricted_prediction == judgment for judgment in judgments)
        totals["typed_correct"] += typed_correct
        totals["unrestricted_correct"] += unrestricted_correct
        if typed_prediction != unrestricted_prediction:
            totals["typed_wins"] += typed_correct
            totals["unrestricted_wins"] += unrestricted_correct
            changes.append(
                {
                    "sentence": sentence,
                    "judgments": judgments,
                    "typed": typed_prediction,
                    "unrestricted": unrestricted_prediction,
                }
            )
    return {**totals, "changes": changes}


def verify(output: Path, workers: int, through: str, inventory: Path) -> None:
    paths = [
        path
        for path in run_paths()
        if path.name != "jcola_holdout"
        and (path.parent.name != "rounds" or path.name <= through)
        and not pending(path, Run.load(path))
    ]
    typed = Grammar()
    unrestricted = Grammar(semantic_cases=False)
    result = {
        "revision": git("rev-parse", "HEAD"),
        "typed": {**size_proxies(typed), "argument_signatures": len(typed._argument_table)},
        "unrestricted": {
            **size_proxies(unrestricted),
            "argument_signatures": len(unrestricted._argument_table),
        },
        "closed": {},
        "fixed_lexicon": {},
    }
    simplify(typed)
    simplify(unrestricted)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        tasks = {
            path: pool.submit(measure, path, typed, unrestricted, simplify_rules=False)
            for path in paths
        }
        diagnostic = next(path for path in paths if path.name == "jcola_diagnostic")
        source = read_json(inventory)
        pairs = {
            name: models(source, (120, 360), grammar)[0]
            for name, grammar in (
                ("typed", Grammar()),
                ("unrestricted", Grammar(semantic_cases=False)),
            )
        }
        fixed = {
            name: pool.submit(measure, diagnostic, model, pairs["unrestricted"][name])
            for name, model in pairs["typed"].items()
        }
        for path, future in tasks.items():
            key = path.relative_to(REPO).as_posix()
            result["closed"][key] = future.result()
            print(key, result["closed"][key]["items"], flush=True)
        for name, future in fixed.items():
            result["fixed_lexicon"][name] = future.result()
            print(name, result["fixed_lexicon"][name]["items"], flush=True)
    write_json(output, result)


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--workers", type=int, default=2)
    cli.add_argument("--through", default="round_021")
    cli.add_argument("--inventory", type=Path, default=REPO / INVENTORY)
    args = cli.parse_args()
    verify(args.output, args.workers, args.through, args.inventory)


if __name__ == "__main__":
    main()
