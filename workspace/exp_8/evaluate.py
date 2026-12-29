import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json

from .grammar import Language, grammar


def digest(values: list[str] | list[tuple[bool, bool]]) -> str:
    return sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()


def evaluate(language: Language, corpus: Path) -> dict:
    manifests = sorted(corpus.rglob("manifest.json"))
    if not manifests:
        raise ValueError(f"No run manifests under {corpus}")

    judgments: dict[str, Counter[bool]] = defaultdict(Counter)
    for manifest in manifests:
        directory = manifest.parent
        run = Run.load(directory)
        responses = load_responses(directory, run)
        if run.language != language or len(responses) != len(run.requests):
            raise ValueError(f"Wrong language or incomplete response set: {directory}")
        sentences = {item.id: item.sentence for item in run.items}
        for response in responses:
            for key, answer in response.answers.items():
                judgments[sentences[key]][answer] += 1

    model = grammar(language)
    sentences = sorted(judgments)
    predictions = [(model.accepts(sentence), model.segmentable(sentence)) for sentence in sentences]
    return {
        "manifests": len(manifests),
        "distinct_sentences": len(sentences),
        "judgments": sum(counts.total() for counts in judgments.values()),
        "matches": sum(
            judgments[sentence][accepted]
            for sentence, (accepted, _) in zip(sentences, predictions, strict=True)
        ),
        "lexically_covered_sentences": sum(covered for _, covered in predictions),
        "sentences_sha256": digest(sentences),
        "predictions_sha256": digest(predictions),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate one exp8 grammar on saved observations.")
    parser.add_argument("language", choices=("en", "ja"))
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--check", action="store_true", help="Verify the frozen corpus comparison.")
    args = parser.parse_args()
    result = evaluate(args.language, args.corpus)
    if args.check:
        reference = read_json(Path(__file__).with_name("comparison.json"))
        if result != reference["languages"][args.language]["corpus"]:
            raise ValueError(f"Corpus or predictions differ from the exp8 reference: {result}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
