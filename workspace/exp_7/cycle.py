import argparse
import ast
import subprocess
from pathlib import Path

from llm_linguistics.collection import load_responses, prepare
from llm_linguistics.data import Item, Run, read_json, write_json
from llm_linguistics.evaluation import evaluate

from .grammar import Grammar

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
THEORY_FILES = (
    HERE / "grammar.py",
    HERE / "lexicon.py",
    HERE / "active.json",
    HERE / "experiments" / "extensions.py",
    HERE / "experiments" / "nominal_proposals.py",
    HERE / "experiments" / "clausal_proposals.py",
    HERE / "experiments" / "complement_proposals.py",
    HERE / "experiments" / "parallel_proposals.py",
)


def git(*arguments: str) -> str:
    return subprocess.check_output(["git", *arguments], cwd=REPO, text=True).strip()


def predictions(grammar: Grammar, items: list[Item]) -> dict[str, float]:
    return {item.id: float(grammar.accepts(item.sentence)) for item in items}


def complexity(grammar: Grammar) -> dict[str, int]:
    source = THEORY_FILES[0].read_text()
    nodes = list(ast.walk(ast.parse(source)))
    return {
        "syntax_source_bytes": len(source.encode()),
        "active_rule_families": len(grammar.extensions),
        "syntax_branches": sum(isinstance(node, ast.If | ast.IfExp) for node in nodes),
        "rule_declaration_sites": sum(
            isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "add"
            for node in nodes
        ),
        "productions": sum(len(rules) for rules in grammar.rules.values()),
        "lexical_categories": len(grammar.lexicon),
        "lexical_surfaces": len(set().union(*grammar.lexicon.values())),
    }


def freeze(
    directory: Path, seed: int, batch_size: int, repeats: int, backend: str = "agent"
) -> None:
    cases = directory / "cases.json"
    hypothesis = directory / "hypothesis.json"
    paths = (*THEORY_FILES, cases, *((hypothesis,) if hypothesis.exists() else ()))
    if git("status", "--porcelain", "--", *(str(path.relative_to(REPO)) for path in paths)):
        raise ValueError("Commit the grammar, lexicon and case pairs before freezing predictions.")
    frozen = directory / "freeze.json"
    if frozen.exists() or (directory / "manifest.json").exists():
        raise ValueError(f"Run already frozen: {directory}")
    items: list[Item] = []
    groups: dict[str, str] = {}
    seen_pairs: set[str] = set()
    for pair in read_json(cases):
        name, condition, sentences = pair["name"], pair["condition"], pair["sentences"]
        if name in seen_pairs or len(sentences) != 2:
            raise ValueError("Every case must have a unique pair name and two members.")
        seen_pairs.add(name)
        for sentence in sentences:
            item = Item(f"i{len(items) + 1:03}", sentence, condition)
            items.append(item)
            groups[item.id] = name
    if len({item.sentence for item in items}) != len(items):
        raise ValueError("The sentences in a panel must be distinct.")
    grammar = Grammar()
    run = prepare(
        items,
        seed=seed,
        batch_size=batch_size,
        repeats=repeats,
        backend=backend,
        separate_groups=groups,
    )
    run.save(directory)
    write_json(
        frozen,
        {
            "revision": git("rev-parse", "HEAD"),
            "complexity": complexity(grammar),
            "pairs": groups,
            "predictions": predictions(grammar, items),
            "lexically_covered": {item.id: grammar.segmentable(item.sentence) for item in items},
        },
    )


def score(directory: Path, grammar: Grammar) -> dict:
    run = Run.load(directory)
    frozen = read_json(directory / "freeze.json")
    current = predictions(grammar, run.items)
    responses = load_responses(directory, run)
    evaluated = evaluate(run, responses, {"frozen": frozen["predictions"], "current": current})
    by_id = {item.id: item.sentence for item in run.items}
    errors = []
    for response in responses:
        for item_id, answer in response.answers.items():
            before = bool(frozen["predictions"][item_id])
            after = bool(current[item_id])
            if before != answer or after != answer:
                errors.append(
                    {
                        "request": response.request_id,
                        "item": item_id,
                        "pair": frozen["pairs"][item_id],
                        "sentence": by_id[item_id],
                        "observed": answer,
                        "frozen": before,
                        "current": after,
                        "covered_at_freeze": frozen["lexically_covered"][item_id],
                    }
                )
    return {
        "frozen_revision": frozen["revision"],
        "evaluation_revision": git("rev-parse", "HEAD"),
        "current_extensions": list(grammar.extensions),
        "frozen_complexity": frozen["complexity"],
        "current_complexity": complexity(grammar),
        **evaluated,
        "errors": errors,
    }


def compare(output: Path) -> None:
    grammar = Grammar()
    rounds = {}
    for path in sorted((HERE / "rounds").glob("*/manifest.json")):
        directory = path.parent
        results = score(directory, grammar)
        rounds[directory.name] = {
            "predicted_at": results["frozen_revision"],
            "judgments": results["coverage"]["judgments"],
            "frozen_accuracy": results["theories"]["frozen"]["accuracy"],
            "current_accuracy": results["theories"]["current"]["accuracy"],
            "frozen_complexity": results["frozen_complexity"],
        }
    write_json(
        output,
        {
            "revision": git("rev-parse", "HEAD"),
            "current_complexity": complexity(grammar),
            "rounds": rounds,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    subcommands = parser.add_subparsers(dest="action", required=True)
    prepare_run = subcommands.add_parser("prepare")
    prepare_run.add_argument("round")
    prepare_run.add_argument("--seed", type=int, required=True)
    prepare_run.add_argument("--batch-size", type=int, default=8)
    prepare_run.add_argument("--repeats", type=int, default=1)
    prepare_run.add_argument("--backend", choices=("agent", "codex"), default="agent")
    score_run = subcommands.add_parser("score")
    score_run.add_argument("round")
    score_run.add_argument("--output", type=Path)
    compare_runs = subcommands.add_parser("compare")
    compare_runs.add_argument("output", type=Path)
    subcommands.add_parser("stats")
    args = parser.parse_args()
    if args.action == "prepare":
        freeze(HERE / "rounds" / args.round, args.seed, args.batch_size, args.repeats, args.backend)
    elif args.action == "score":
        directory = HERE / "rounds" / args.round
        write_json(args.output or directory / "score.json", score(directory, Grammar()))
    elif args.action == "compare":
        compare(args.output)
    else:
        import json

        print(json.dumps(complexity(Grammar()), indent=2))


if __name__ == "__main__":
    main()
