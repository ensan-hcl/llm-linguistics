import argparse
import json
from hashlib import sha256
from typing import cast

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.mdl import Example
from workspace.compare_mdl import ROOT

from .grammar import Grammar, Language, Vocabulary
from .report import COUNTS, EXP9, HERE, LANGUAGES, grammar_probabilities, score_model
from .vocabulary_report import closed_bundle, predict_bundles

PANEL = HERE / "heldout"
MODES: tuple[Vocabulary, ...] = ("closed", "expanded")


def freeze(runs: dict[Language, Run]) -> None:
    previous = read_json(HERE / "vocabulary_results.json")
    bundles = {"closed": closed_bundle(ROOT), "expanded": EXP9.bundle(ROOT)}
    examples: list[Example] = [
        (language, item.sentence) for language, run in runs.items() for item in run.items
    ]
    fingerprints = {name: sha256(bundle).hexdigest() for name, bundle in bundles.items()}
    if any(
        digest != previous["models"][name]["grammar_zip_sha256"]
        for name, digest in fingerprints.items()
    ):
        raise ValueError("Grammar bundles differ from the saved vocabulary comparison.")

    predictions = predict_bundles(bundles, examples)
    frozen = {}
    for name in MODES:
        predicted = predictions[name]
        calibration = previous["models"][name]["segments"]["all"]["by_language"]
        offset = 0
        rows = {}
        for language, run in runs.items():
            count = calibration[language]["judgments"]
            grammar = Grammar(language, name)
            rows[language] = {
                "calibration_errors": count - calibration[language]["matches"],
                "calibration_judgments": count,
                "predictions": {
                    item.id: {
                        "accepts": predicted[offset + index],
                        "segmentable": grammar.segmentable(item.sentence),
                    }
                    for index, item in enumerate(run.items)
                },
            }
            offset += len(run.items)
        frozen[name] = {"grammar_zip_sha256": fingerprints[name], "by_language": rows}

    write_json(
        PANEL / "predictions.json",
        {
            "calibration_corpus": previous["corpus"],
            "manifest_sha256": {
                language: sha256((PANEL / language / "manifest.json").read_bytes()).hexdigest()
                for language in runs
            },
            "models": frozen,
        },
    )


def report(runs: dict[Language, Run]) -> dict:
    frozen = read_json(PANEL / "predictions.json")
    answers = {}
    source_ids = set()
    for language, run in runs.items():
        directory = PANEL / language
        manifest_digest = sha256((directory / "manifest.json").read_bytes()).hexdigest()
        if manifest_digest != frozen["manifest_sha256"][language]:
            raise ValueError(f"The {language} manifest differs from the frozen panel.")
        responses = load_responses(directory, run)
        if len(responses) != len(run.requests):
            raise ValueError(f"The {language} panel has incomplete responses.")
        for response in responses:
            if response.audit != "codex_events" or response.source_id in source_ids:
                raise ValueError("Expected a fresh, audited Codex session for each response.")
            source_ids.add(response.source_id)
        answers[language] = {
            key: judgment for response in responses for key, judgment in response.answers.items()
        }

    models = {}
    for name, model in frozen["models"].items():
        rows = model["by_language"]
        noise = COUNTS.pack(
            *(
                rows[language][key]
                for language in LANGUAGES
                for key in ("calibration_errors", "calibration_judgments")
            )
        )
        by_language = {}
        for language, run in runs.items():
            examples: list[Example] = [(language, item.sentence) for item in run.items]
            records = [rows[language]["predictions"][item.id] for item in run.items]
            predictions = [record["accepts"] for record in records]
            observed = [answers[language][item.id] for item in run.items]
            score = score_model(0, grammar_probabilities(noise, examples, predictions), observed)
            by_language[language] = {
                "judgments": len(observed),
                "matches": sum(a == b for a, b in zip(predictions, observed, strict=True)),
                "segmentable": sum(record["segmentable"] for record in records),
                "answer_bits": score["answer_bits"],
                "answer_bits_per_judgment": round(score["answer_bits"] / len(observed), 6),
            }
        judgments = sum(row["judgments"] for row in by_language.values())
        answer_bits = round(sum(row["answer_bits"] for row in by_language.values()), 6)
        models[name] = {
            "judgments": judgments,
            "matches": sum(row["matches"] for row in by_language.values()),
            "segmentable": sum(row["segmentable"] for row in by_language.values()),
            "answer_bits": answer_bits,
            "answer_bits_per_judgment": round(answer_bits / judgments, 6),
            "by_language": by_language,
        }
    return {
        "calibration_judgments": frozen["calibration_corpus"]["judgments"],
        "sessions": len(source_ids),
        "models": models,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze or score the independent exp9 panel.")
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    languages = cast("tuple[Language, ...]", LANGUAGES)
    runs = {language: Run.load(PANEL / language) for language in languages}
    if args.freeze:
        freeze(runs)
    else:
        print(json.dumps(report(runs), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
