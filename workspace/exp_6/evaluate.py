import argparse
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json, write_json

from .grammar import Grammar

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Judgment:
    group: str
    sentence: str
    accepted: bool


def observations(corpus: Path) -> tuple[int, int, list[Judgment]]:
    manifests = sorted(corpus.rglob("manifest.json"))
    if not manifests:
        raise ValueError(f"No run manifests under {corpus}")
    judgments = []
    item_count = 0
    for manifest in manifests:
        directory = manifest.parent
        run = Run.load(directory)
        responses = load_responses(directory, run)
        if len(responses) != len(run.requests):
            raise ValueError(f"Incomplete run: {directory}")
        item_count += len(run.items)
        series = directory.relative_to(corpus).parts
        if series[0] == "rounds":
            metadata = read_json(directory / "challenge.json")["metadata"]
            groups = {
                item.id: "jblimp"
                if metadata[item.id]["source"].startswith("jblimp_")
                else "authored"
                for item in run.items
            }
        else:
            group = "/".join(series[:2]) if series[0] == "external" else "/".join(series[:1])
            groups = dict.fromkeys((item.id for item in run.items), group)
        sentences = {item.id: item.sentence for item in run.items}
        judgments.extend(
            Judgment(groups[item_id], sentences[item_id], answer)
            for response in responses
            for item_id, answer in response.answers.items()
        )
    return len(manifests), item_count, judgments


@cache
def model() -> Grammar:
    return Grammar()


def predict(sentence: str) -> tuple[bool, bool]:
    return model().accepts(sentence), model().segmentable(sentence)


def summarize(
    judgments: list[Judgment],
    predictions: dict[str, tuple[bool, bool]],
    reference: dict[str, tuple[bool, bool]],
) -> dict:
    groups: dict[str, Counter[str]] = defaultdict(Counter)
    for judgment in judgments:
        accepted, segmentable = predictions[judgment.sentence]
        old_accepted, old_segmentable = reference[judgment.sentence]
        correct = accepted == judgment.accepted
        old_correct = old_accepted == judgment.accepted
        for group in ("all", judgment.group):
            counts = groups[group]
            counts["judgments"] += 1
            counts["observed_accepts"] += judgment.accepted
            counts["exp5_correct"] += old_correct
            counts["exp6_correct"] += correct
            counts["exp6_only_correct"] += correct and not old_correct
            counts["exp5_only_correct"] += old_correct and not correct
            counts["segmentable"] += segmentable
            counts["correct_when_segmentable"] += correct and segmentable
            counts["coverage_changes"] += segmentable != old_segmentable
    return {group: dict(counts) for group, counts in sorted(groups.items())}


def report(corpus: Path, reference_path: Path, workers: int) -> dict:
    n_runs, n_items, judgments = observations(corpus)
    sentences = sorted({judgment.sentence for judgment in judgments})
    fingerprint = hashlib.sha256(json.dumps(sentences, ensure_ascii=False).encode()).hexdigest()
    frozen = read_json(reference_path)
    if frozen["sentences_sha256"] != fingerprint or len(sentences) != frozen["sentences"]:
        raise ValueError("Corpus sentences differ from the frozen comparison.")
    reference = {
        sentence: (accepted == "1", segmentable == "1")
        for sentence, accepted, segmentable in zip(
            sentences, frozen["predictions"], frozen["segmentable"], strict=True
        )
    }
    if workers == 1:
        predictions = dict(zip(sentences, map(predict, sentences), strict=True))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            predictions = dict(
                zip(sentences, pool.map(predict, sentences, chunksize=16), strict=True)
            )
    responses: dict[str, set[bool]] = defaultdict(set)
    for judgment in judgments:
        responses[judgment.sentence].add(judgment.accepted)
    return {
        "exp5_revision": frozen["revision"],
        "manifests": n_runs,
        "items": n_items,
        "distinct_sentences": len(sentences),
        "sentences_with_both_judgments": sum(len(answers) == 2 for answers in responses.values()),
        "changed_sentences": [
            sentence for sentence in sentences if predictions[sentence] != reference[sentence]
        ],
        "scores": summarize(judgments, predictions, reference),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare on all recorded judgments in a corpus.")
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--reference", type=Path, default=HERE / "exp5_predictions.json")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = report(args.corpus, args.reference, args.workers)
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
