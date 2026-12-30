import argparse
import json
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import fsum, gcd, log2
from pathlib import Path
from struct import Struct

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json
from llm_linguistics.mdl import (
    Example,
    Probability,
    decode_answers,
    encode_answers,
    encode_corrections,
    predict,
)
from workspace.compare_mdl import ROOT, THEORIES, Theory, corpus, direct_baseline

from .sample import PANEL_DIRECTORIES

HERE = Path(__file__).resolve().parent
LANGUAGES = ("en", "ja")
COUNTS = Struct(">4I")
EXP9 = Theory(
    entrypoints={
        language: ("workspace.exp_9.grammar", "Grammar", language) for language in LANGUAGES
    },
    components={
        "grammar": ("exp_9/japanese/phrases.cfg", "exp_9/english/phrases.cfg"),
        "lexicon": (
            "exp_9/japanese/inventory.py",
            "exp_9/japanese/morphology.py",
            "exp_9/english/lexicon.py",
            "exp_9/vocabulary_data/en.json",
            "exp_9/vocabulary_data/ja.json",
        ),
        "code": (
            "exp_9/__init__.py",
            "exp_9/grammar.py",
            "exp_9/syntax.py",
            "exp_9/japanese/__init__.py",
            "exp_9/japanese/syntax.py",
            "exp_9/english/__init__.py",
            "exp_9/english/syntax.py",
            "exp_9/vocabulary.py",
        ),
    },
)


def json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def dictionary_code(examples: list[Example], observed: list[bool]) -> bytes:
    counts: dict[Example, Counter[bool]] = {}
    for example, answer in zip(examples, observed, strict=True):
        counts.setdefault(example, Counter())[answer] += 1
    rows = []
    for (language, sentence), answers in sorted(counts.items()):
        positive, total = answers[True], answers.total()
        divisor = gcd(positive, total)
        rows.append((language, sentence, positive // divisor, total // divisor))
    return zlib.compress(json_bytes(rows), level=9)


def dictionary_probabilities(payload: bytes, examples: list[Example]) -> list[Probability]:
    table = {
        (language, sentence): (positive, total)
        for language, sentence, positive, total in json.loads(zlib.decompress(payload))
    }
    return [table.get(example, (1, 2)) for example in examples]


def noise_code(examples: list[Example], predictions: list[bool], observed: list[bool]) -> bytes:
    errors: Counter[str] = Counter()
    totals: Counter[str] = Counter()
    for (language, _), prediction, answer in zip(examples, predictions, observed, strict=True):
        errors[language] += prediction != answer
        totals[language] += 1
    return COUNTS.pack(
        *(count for language in LANGUAGES for count in (errors[language], totals[language]))
    )


def grammar_probabilities(
    payload: bytes, examples: list[Example], predictions: list[bool]
) -> list[Probability]:
    counts = iter(COUNTS.unpack(payload))
    # The half-count smooths both outcomes, so every new answer has a finite code length.
    rates = {
        language: (2 * errors + 1, 2 * total + 2)
        for language, (errors, total) in zip(
            LANGUAGES, zip(counts, counts, strict=True), strict=True
        )
    }
    result = []
    for (language, _), prediction in zip(examples, predictions, strict=True):
        flips, total = rates[language]
        result.append((total - flips if prediction else flips, total))
    return result


def score_model(
    theory_bytes: int, probabilities: list[Probability], observed: list[bool]
) -> dict[str, int | float]:
    encoded = encode_answers(probabilities, observed)
    if decode_answers(probabilities, encoded) != observed:
        raise ValueError("The answer stream did not reconstruct the saved observations.")
    answer_bits = fsum(
        log2(total) - log2(positive if answer else total - positive)
        for (positive, total), answer in zip(probabilities, observed, strict=True)
    )
    return {
        "model_bytes": theory_bytes,
        "answer_bits": round(answer_bits, 6),
        "total_bits": round(8 * theory_bytes + answer_bits, 6),
        "verified_answer_stream_bytes": len(encoded),
    }


def direct_growth(examples: list[Example], observed: list[bool], old_count: int) -> dict:
    result = {}
    for name, slots, answers in (
        ("legacy", examples[:old_count], observed[:old_count]),
        ("expanded", examples, observed),
    ):
        encoded_examples = zlib.compress(json_bytes(slots), level=9)
        assert json.loads(zlib.decompress(encoded_examples)) == [list(slot) for slot in slots]
        result[name] = {
            "judgments": len(answers),
            "judgment_bytes": direct_baseline(answers)["judgments_bytes"],
            "ordered_example_bytes": len(encoded_examples),
        }
    return result


def random_panel() -> dict:
    result = {}
    for language in LANGUAGES:
        directory = HERE / "rounds" / language
        run = Run.load(directory)
        predictions = read_json(directory / "exp8_predictions.json")
        responses = load_responses(directory, run)
        accepted = sum(answer for response in responses for answer in response.answers.values())
        result[language] = {
            "judgments": len(run.items),
            "accepted": accepted,
            "sessions": len(responses),
            "exp8_matches": sum(
                predictions[key] == answer
                for response in responses
                for key, answer in response.answers.items()
            ),
        }
    return result


def report() -> dict:
    examples, observed, summary = corpus(
        ROOT,
        read_judgments=True,
        through=9,
        exclude=tuple(HERE / name for name in PANEL_DIRECTORIES[1:]),
    )
    old_examples, old_observed, _ = corpus(ROOT, read_judgments=True, through=8)
    old_count = len(old_observed)
    if old_examples != examples[:old_count] or old_observed != observed[:old_count]:
        raise ValueError("The legacy judgments must be the prefix of the expanded corpus.")
    bundles = {
        "exp8": THEORIES["exp8"].bundle(ROOT),
        "exp9": EXP9.bundle(ROOT),
    }
    with ThreadPoolExecutor(max_workers=2) as pool:
        predicted = dict(
            zip(bundles, pool.map(predict, bundles.values(), [examples] * 2), strict=True)
        )
    dictionary = dictionary_code(examples, observed)
    lookup = dictionary_probabilities(dictionary, examples)
    models = {
        "one_bit": score_model(0, [(1, 2)] * len(examples), observed),
        "dictionary": score_model(len(dictionary), lookup, observed),
    }
    theory_zip = {}
    for name, bundle in bundles.items():
        predictions = predicted[name]
        parameters = noise_code(examples, predictions, observed)
        models[name] = score_model(
            len(bundle) + len(parameters),
            grammar_probabilities(parameters, examples, predictions),
            observed,
        )
        theory_zip[name] = {
            "bytes": len(bundle),
            "sha256": sha256(bundle).hexdigest(),
            "expanded_correction_bytes": len(encode_corrections(predictions, observed)),
            "legacy_correction_bytes": len(
                encode_corrections(predictions[:old_count], old_observed)
            ),
            "noise_parameter_bytes": len(parameters),
        }
    disagreements = [
        index
        for index, (left, right) in enumerate(
            zip(predicted["exp8"], predicted["exp9"], strict=True)
        )
        if left != right
    ]
    return {
        "corpus": {**summary, "judgments_sha256": sha256(bytes(observed)).hexdigest()},
        "sample": random_panel(),
        "grammar_zip": theory_zip,
        "prediction_disagreements": {
            "legacy": sum(index < old_count for index in disagreements),
            "new": sum(index >= old_count for index in disagreements),
        },
        "point_query": {"dictionary_keys": len(set(examples)), "models": models},
        "batch_direct": direct_growth(examples, observed, old_count),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Score exp9 with single-sentence MDL.")
    parser.parse_args()
    print(json.dumps(report(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
