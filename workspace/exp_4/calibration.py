import argparse
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from llm_linguistics.collection import Response, load_responses
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.evaluation import evaluate


def category(item: str, predictions: Mapping[str, float], covered: Collection[str]) -> str:
    if item not in covered:
        return "unknown"
    return "accepted" if predictions[item] >= 0.5 else "rejected"


def fit(
    ids: Collection[str],
    predictions: Mapping[str, float],
    covered: Collection[str],
    responses: Sequence[Response],
) -> dict[str, float]:
    yes = dict.fromkeys(("accepted", "rejected", "unknown"), 1)
    count = dict.fromkeys(yes, 2)
    for response in responses:
        for item, answer in response.answers.items():
            if item in ids:
                group = category(item, predictions, covered)
                yes[group] += answer
                count[group] += 1
    return {group: yes[group] / count[group] for group in yes}


def cross_validate(directory: Path, output: Path) -> None:
    run = Run.load(directory)
    responses = load_responses(directory, run)
    if len(responses) != len(run.requests):
        raise ValueError(f"Incomplete run: {directory}")
    predictions = read_json(directory / "predictions.json")
    segmentable = read_json(directory / "provenance.json")["segmentable"]
    calibrated = {name: {} for name in predictions}
    models = {}
    for condition in sorted({item.condition for item in run.items}):
        held_out = {item.id for item in run.items if item.condition == condition}
        train = {item.id for item in run.items} - held_out
        models[condition] = {}
        for name, values in predictions.items():
            covered = set(segmentable[name])
            probabilities = fit(train, values, covered, responses)
            models[condition][name] = probabilities
            calibrated[name].update(
                {item: probabilities[category(item, values, covered)] for item in held_out}
            )
    score = evaluate(
        run,
        responses,
        predictions | {f"{name}_calibrated": values for name, values in calibrated.items()},
    )
    write_json(output, {"run": directory.name, "held_out_strata": models, "evaluation": score})


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("run", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    cross_validate(args.run, args.output)


if __name__ == "__main__":
    main()
