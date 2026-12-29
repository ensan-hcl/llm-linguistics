import argparse
from pathlib import Path

from llm_linguistics.collection import load_responses, prepare
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.evaluation import evaluate

from ..cycle import REPO, ROOT, git


def freeze(
    source: Path,
    directory: Path,
    ids: list[str],
    seed: int,
    repeats: int,
    *,
    batch_size: int = 1,
) -> None:
    original = Run.load(source)
    selected = set(ids)
    items = [item for item in original.items if item.id in selected]
    if len(items) != len(ids):
        raise ValueError("Expected unique item IDs from the source run.")
    run = prepare(
        items,
        backend="codex",
        language="ja",
        variety="現代標準日本語",
        seed=seed,
        batch_size=batch_size,
        repeats=repeats,
    )
    frozen = read_json(source / "predictions.json")
    write_json(
        directory / "predictions.json",
        {name: {key: values[key] for key in ids} for name, values in frozen.items()},
    )
    write_json(
        directory / "design.json",
        {
            "revision": git("rev-parse", "HEAD"),
            "source": source.relative_to(REPO).as_posix(),
            "original_items": ids,
            "batch_size": batch_size,
        },
    )
    run.save(directory)


def score(directory: Path) -> None:
    run = Run.load(directory)
    responses = load_responses(directory, run)
    predictions = read_json(directory / "predictions.json")
    report = evaluate(run, responses, predictions)
    source = REPO / read_json(directory / "design.json")["source"]
    original = read_json(source / "report.json")["items"]
    for item in run.items:
        report["items"][item.id].update(
            sentence=item.sentence,
            original=original[item.id]["grammaticality"],
            repetitions=[r.answers[item.id] for r in responses if item.id in r.answers],
        )
    write_json(directory / "report.json", report)


def main() -> None:
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest="command", required=True)
    start = commands.add_parser("freeze")
    start.add_argument("run")
    start.add_argument("name")
    start.add_argument("ids", nargs="+")
    start.add_argument("--seed", type=int, required=True)
    start.add_argument("--repeats", type=int, default=4)
    start.add_argument("--batch-size", type=int, default=1)
    start.add_argument("--external", action="store_true")
    finish = commands.add_parser("score")
    finish.add_argument("name")
    args = cli.parse_args()
    destination = ROOT / "diagnostics" / args.name
    if args.command == "freeze":
        source = ROOT / ("external" if args.external else "rounds") / args.run
        freeze(source, destination, args.ids, args.seed, args.repeats, batch_size=args.batch_size)
    else:
        score(destination)


if __name__ == "__main__":
    main()
