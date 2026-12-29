import argparse
import json
from collections.abc import Iterable
from functools import cache
from pathlib import Path

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json, write_json

from ..cycle import HERE, complexity, predictions
from ..grammar import Grammar

HOLDOUT = "round_005"


def observations(directory: Path) -> list[tuple[str, bool]]:
    run = Run.load(directory)
    responses = load_responses(directory, run)
    if len(responses) != len(run.requests):
        raise ValueError(f"Incomplete observations in {directory.name}")
    sentences = {item.id: item.sentence for item in run.items}
    return [
        (sentences[item], judgment)
        for response in responses
        for item, judgment in response.answers.items()
    ]


def optimize(round_name: str, proposal: str) -> None:
    directory = HERE / "rounds" / round_name
    destination = directory / "decision.json"
    if destination.exists() or round_name == HOLDOUT or not round_name.startswith("round_"):
        raise ValueError(f"Round is ineligible for selection: {round_name}")
    hypothesis = directory / "hypothesis.json"
    if hypothesis.exists() and read_json(hypothesis)["candidate"] != proposal:
        raise ValueError("The proposal does not match the registered candidate.")
    before = Grammar()
    active = frozenset(before.extensions)
    frozen = read_json(directory / "freeze.json")
    if predictions(before, Run.load(directory).items) != frozen["predictions"]:
        raise ValueError("The starting grammar disagrees with the frozen predictions.")
    fresh = observations(directory)
    history = [
        observation
        for manifest in sorted(directory.parent.glob("round_*/manifest.json"))
        if manifest.parent.name < round_name and manifest.parent.name != HOLDOUT
        for observation in observations(manifest.parent)
    ]
    sample = (*history, *fresh)
    sentences = tuple(dict.fromkeys(sentence for sentence, _ in sample))

    @cache
    def results(extensions: frozenset[str]) -> dict[str, bool]:
        model = Grammar(extensions)
        return {sentence: model.accepts(sentence) for sentence in sentences}

    def matches(answers: dict[str, bool], cases: Iterable[tuple[str, bool]]) -> int:
        return sum(answers[sentence] == judgment for sentence, judgment in cases)

    def summarize(extensions: frozenset[str]) -> dict:
        answers = results(extensions)
        model = Grammar(extensions)
        return {
            "active": list(model.extensions),
            "prior_matches": matches(answers, history),
            "new_matches": matches(answers, fresh),
            "prior_matches_lost": sum(
                prior[sentence] == judgment and answers[sentence] != judgment
                for sentence, judgment in history
            ),
            "complexity": complexity(model),
        }

    prior = results(active)
    candidate = active | {proposal}
    candidate_result = summarize(candidate)
    start_result = summarize(active)
    gain = candidate_result["new_matches"] - start_result["new_matches"]
    compact = (
        candidate_result["complexity"]["productions"] < start_result["complexity"]["productions"]
        and results(candidate) == prior
    )
    accepted = candidate_result["prior_matches_lost"] == 0 and (gain > 0 or compact)
    selected = candidate if accepted else active
    ablations = []
    # Try removing each independent extension while preserving all observed predictions.
    # Previously retained components are tested again after each successful removal.
    while True:
        omitted = next(
            (
                extension
                for extension in sorted(selected)
                if results(selected - {extension}) == results(selected)
            ),
            None,
        )
        if omitted is None:
            break
        selected -= {omitted}
        ablations.append(omitted)

    selection = summarize(selected)
    write_json(
        destination,
        {
            "proposal": proposal,
            "previous_observations": len(history),
            "new_observations": len(fresh),
            "before": start_result,
            "candidate": candidate_result,
            "accepted": accepted,
            "removed_by_ablation": ablations,
            "ablation_eligible_families": len(candidate if accepted else active),
            "selected": selection,
        },
    )
    (HERE / "active.json").write_text(json.dumps(selection["active"], indent=2) + "\n")
    print(
        f"{round_name} {proposal}: {start_result['new_matches']}/{len(fresh)} → "
        f"{selection['new_matches']}/{len(fresh)}; {'accepted' if accepted else 'retained'}; "
        f"{selection['complexity']['productions']} productions"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("round")
    parser.add_argument("proposal")
    args = parser.parse_args()
    optimize(args.round, args.proposal)
