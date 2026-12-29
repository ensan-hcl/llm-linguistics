import argparse
from collections import Counter, defaultdict
from pathlib import Path

from llm_linguistics.data import Run, read_json, write_json

from ..cycle import ROOT, git, stats


def summarize(output: Path, through: str) -> None:
    totals: dict[str, Counter[str]] = defaultdict(Counter)
    rounds = {}
    for path in sorted((ROOT / "rounds").glob("round_*/report.json")):
        directory = path.parent
        if directory.name > through:
            continue
        run = Run.load(directory)
        score = read_json(path)
        frozen = read_json(directory / "predictions.json")
        challenge = read_json(directory / "challenge.json")
        by_source: dict[str, Counter[str]] = defaultdict(Counter)
        for item in run.items:
            key = item.id
            source = challenge["metadata"][key]["source"]
            target = score["items"][key]["grammaticality"] >= 0.5
            exp3, exp4 = ((frozen[name][key] >= 0.5) == target for name in ("exp3", "exp4"))
            groups = [by_source[source]]
            series = "jblimp" if source.startswith("jblimp_") else "authored"
            groups.append(totals[series])
            if challenge["metadata"][key]["surface_coverage"]:
                groups.append(totals[f"{series}_segmentable_at_freeze"])
            for values in groups:
                values["items"] += 1
                values["exp3_correct"] += exp3
                values["exp4_correct"] += exp4
                values["exp3_only"] += exp3 and not exp4
                values["exp4_only"] += exp4 and not exp3
        rounds[directory.name] = {
            "revision": challenge["theory_revision"],
            "by_source": by_source,
            "alternatives": {
                name: metrics["accuracy"]
                for name, metrics in score["theories"].items()
                if name not in {"exp3", "exp4"}
            },
        }
    write_json(
        output,
        {
            "revision": git("rev-parse", "HEAD"),
            "complexity": stats(),
            "frozen_totals": totals,
            "rounds": rounds,
        },
    )


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--through", required=True)
    args = cli.parse_args()
    summarize(args.output, args.through)


if __name__ == "__main__":
    main()
