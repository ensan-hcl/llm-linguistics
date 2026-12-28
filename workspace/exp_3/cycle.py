import argparse
import json
import subprocess
from pathlib import Path

from llm_linguistics.collection import load_responses, pending
from llm_linguistics.data import Run, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.redteam import freeze_challenge, load_proposals, score_challenge
from llm_linguistics.theory import predict
from workspace.exp_2.grammar import Grammar as Baseline

ROOT = Path(__file__).parent
WORKSPACE = ROOT.parent


def get_grammar(name: str) -> Baseline:
    if name == "baseline":
        return Baseline()
    if name == "current":
        from .grammar import Grammar

        return Grammar()
    raise ValueError(f"Unknown theory: {name}")


def revision() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def histories() -> list[Path]:
    return [
        WORKSPACE / "exp_2" / "runs" / "terra_200",
        WORKSPACE / "exp_2" / "runs" / "terra_transfer_40",
        *sorted((ROOT / "rounds").glob("*/manifest.json")),
    ]


def run_paths() -> list[Path]:
    return [path.parent if path.name == "manifest.json" else path for path in histories()]


def prepare(args: argparse.Namespace) -> None:
    directory = ROOT / "rounds" / args.round
    paths = sorted((ROOT / "proposals" / args.round).glob("*.json"))
    grammar = get_grammar(args.theory)
    previous = [
        item.sentence for path in run_paths() if path != directory for item in Run.load(path).items
    ]
    theories = {args.theory: lambda sentence: float(grammar.accepts(sentence))}
    if args.theory != "baseline":
        baseline = Baseline()
        theories["baseline"] = lambda sentence: float(baseline.accepts(sentence))
    run = freeze_challenge(
        directory,
        load_proposals(paths),
        theories,
        active=args.theory,
        revision=revision(),
        coverage=grammar.segmentable,
        previous=previous,
        seed=args.seed,
        batch_size=args.batch_size,
    )
    print(f"{len(run.items)} items / {len(run.requests)} requests; {directory}")


def regressions(args: argparse.Namespace) -> None:
    current = get_grammar(args.theory)
    baseline = Baseline()
    result = {"theory_revision": revision(), "runs": {}}
    for path in run_paths():
        run = Run.load(path)
        if pending(path, run):
            continue
        predictions = predict(
            run.items,
            {
                "baseline": lambda sentence: float(baseline.accepts(sentence)),
                args.theory: lambda sentence: float(current.accepts(sentence)),
            },
        )
        responses = load_responses(path, run)
        report = evaluate(run, responses, predictions)
        observed = {key: value for response in responses for key, value in response.answers.items()}
        report["errors"] = [
            {
                "sentence": item.sentence,
                "condition": item.condition,
                "observed": observed[item.id],
                "prediction": predictions[args.theory][item.id],
                "surface_coverage": current.segmentable(item.sentence),
            }
            for item in run.items
            if (predictions[args.theory][item.id] >= 0.5) != observed[item.id]
        ]
        result["runs"][path.name] = report
        print(path.name, {key: value["accuracy"] for key, value in report["theories"].items()})
    write_json(args.output, result)


def main() -> None:
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest="command", required=True)
    pre = commands.add_parser("prepare")
    pre.add_argument("round")
    pre.add_argument("--theory", default="current", choices=["baseline", "current"])
    pre.add_argument("--seed", type=int, required=True)
    pre.add_argument("--batch-size", type=int, default=20)
    score = commands.add_parser("score")
    score.add_argument("round")
    regress = commands.add_parser("regression")
    regress.add_argument("output", type=Path)
    regress.add_argument("--theory", default="current", choices=["baseline", "current"])
    judge = commands.add_parser("judge")
    judge.add_argument("sentences", nargs="+")
    judge.add_argument("--theory", default="current", choices=["baseline", "current"])
    commands.add_parser("vocabulary")
    args = cli.parse_args()
    if args.command == "prepare":
        prepare(args)
    elif args.command == "score":
        report = score_challenge(ROOT / "rounds" / args.round)
        print(json.dumps(report["challenge"], ensure_ascii=False, indent=2))
    elif args.command == "regression":
        regressions(args)
    elif args.command == "judge":
        grammar = get_grammar(args.theory)
        for sentence in args.sentences:
            print(
                json.dumps(
                    {
                        "sentence": sentence,
                        "grammatical": grammar.accepts(sentence),
                        "surface_coverage": grammar.segmentable(sentence),
                    },
                    ensure_ascii=False,
                )
            )
    elif args.command == "vocabulary":
        from .lexicon import vocabulary

        print(json.dumps(vocabulary(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
