from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random

from .collection import load_responses, prepare
from .data import Item, Run, read_json, write_json
from .evaluation import evaluate
from .theory import Theory, predict


@dataclass(frozen=True)
class Proposal:
    phenomenon: str
    good: str
    bad: str
    rationale: str
    source: str


def load_proposals(paths: Iterable[Path]) -> list[Proposal]:
    return [Proposal(**row, source=path.name) for path in paths for row in read_json(path)]


def freeze_challenge(
    directory: Path,
    proposals: Sequence[Proposal],
    theories: Mapping[str, Theory],
    *,
    active: str,
    revision: str,
    coverage: Callable[[str], bool],
    previous: Iterable[str],
    seed: int,
    batch_size: int = 20,
    language: str = "ja",
    variety: str = "現代標準日本語",
    backend: str = "agent",
    normalize: Callable[[str], str] = str.strip,
) -> Run:
    if active not in theories:
        raise ValueError("Active theory is missing.")
    seen = {normalize(sentence) for sentence in previous}
    valid: list[Proposal] = []
    excluded: list[dict] = []
    for proposal in proposals:
        good, bad = proposal.good.strip(), proposal.bad.strip()
        keys = {normalize(good), normalize(bad)}
        if "" in keys or len(keys) != 2 or keys & seen:
            excluded.append({**asdict(proposal), "reason": "non-novel or incomplete pair"})
            continue
        seen.update(keys)
        valid.append(Proposal(proposal.phenomenon, good, bad, proposal.rationale, proposal.source))
    if not valid:
        raise ValueError("No novel challenge pairs.")
    rng = Random(seed)
    identities = [f"c{i:04}" for i in range(1, 2 * len(valid) + 1)]
    rng.shuffle(identities)
    items: list[Item] = []
    metadata = {}
    for pair, proposal in enumerate(valid, start=1):
        for sentence, conjecture in ((proposal.good, True), (proposal.bad, False)):
            key = identities.pop()
            items.append(Item(key, sentence, proposal.phenomenon))
            metadata[key] = {
                "pair": f"p{pair:03}",
                "source": proposal.source,
                "rationale": proposal.rationale,
                "conjecture": conjecture,
                "surface_coverage": coverage(sentence),
            }
    rng.shuffle(items)
    predictions = predict(items, theories)
    run = prepare(
        items,
        backend=backend,
        language=language,
        variety=variety,
        seed=seed,
        batch_size=min(batch_size, len(valid)),
        separate_groups={key: str(values["pair"]) for key, values in metadata.items()},
    )
    # All theory predictions and red-team conjectures are frozen before observation.
    write_json(
        directory / "challenge.json",
        {
            "active": active,
            "theory_revision": revision,
            "metadata": metadata,
            "excluded": excluded,
        },
    )
    write_json(directory / "predictions.json", predictions)
    run.save(directory)
    return run


def score_challenge(directory: Path) -> dict:
    run = Run.load(directory)
    observations = load_responses(directory, run)
    predictions = read_json(directory / "predictions.json")
    challenge = read_json(directory / "challenge.json")
    report = evaluate(run, observations, predictions)
    active = challenge["active"]
    metadata = challenge["metadata"]
    observed = {key: value for response in observations for key, value in response.answers.items()}
    if run.repeats != 1:
        raise ValueError("Challenge reports currently require one judgment per item.")
    errors = [
        {
            "id": item.id,
            "sentence": item.sentence,
            "condition": item.condition,
            "observed": observed[item.id],
            "prediction": predictions[active][item.id],
            **metadata[item.id],
        }
        for item in run.items
        if (predictions[active][item.id] >= 0.5) != observed[item.id]
    ]
    covered = [key for key, values in metadata.items() if values["surface_coverage"]]
    mismatches = sum(metadata[key]["conjecture"] != judgment for key, judgment in observed.items())
    groups: dict[str, list[str]] = {}
    for key, values in metadata.items():
        groups.setdefault(values["source"], []).append(key)
    by_source = {}
    for source, keys in groups.items():
        pairs = {}
        for key in keys:
            pairs.setdefault(metadata[key]["pair"], []).append(key)
        by_source[source] = {
            "items": len(keys),
            "pairs": len(pairs),
            "conjecture_disagreements": sum(
                metadata[key]["conjecture"] != observed[key] for key in keys
            ),
            "theories": {
                name: {
                    "accuracy": sum((values[key] >= 0.5) == observed[key] for key in keys)
                    / len(keys),
                    "pair_accuracy": sum(
                        all((values[key] >= 0.5) == observed[key] for key in pair)
                        for pair in pairs.values()
                    )
                    / len(pairs),
                }
                for name, values in predictions.items()
            },
        }
    report["challenge"] = {
        "active": active,
        "theory_revision": challenge["theory_revision"],
        "pairs": len(run.items) // 2,
        "red_conjecture_disagreements": mismatches,
        "counterexamples": len(errors),
        "surface_covered_items": len(covered),
        "surface_covered_counterexamples": sum(1 for error in errors if error["surface_coverage"]),
        "surface_gap_counterexamples": sum(not error["surface_coverage"] for error in errors),
        "by_source": by_source,
        "errors": errors,
    }
    write_json(directory / "report.json", report)
    return report
