import argparse
import json
from hashlib import sha256
from pathlib import Path
from typing import cast

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.mdl import Example
from workspace.compare_mdl import ROOT, corpus

from .grammar import Language
from .report import COUNTS, EXP9, HERE, LANGUAGES, grammar_probabilities, noise_code, score_model
from .sample import PANEL_DIRECTORIES
from .vocabulary_report import (
    FIRST_EXPANSION_REVISION,
    SECOND_EXPANSION_REVISION,
    archived_bundle,
    closed_bundle,
    predict_bundles,
)


def freeze(panel: Path, runs: dict[Language, Run]) -> None:
    if any(load_responses(panel / language, run) for language, run in runs.items()):
        raise ValueError("Freeze predictions before collecting any judgments.")
    first = archived_bundle(ROOT, FIRST_EXPANSION_REVISION, EXP9)
    if panel.name == PANEL_DIRECTORIES[1]:
        previous = read_json(HERE / "vocabulary_results.json")
        bundles = {"closed": closed_bundle(ROOT), "expanded": first}
    else:
        previous = read_json(HERE / "second_expansion_results.json")
        bundles = {
            "first_expansion": first,
            "second_expansion": archived_bundle(ROOT, SECOND_EXPANSION_REVISION, EXP9),
        }
    excluded = tuple(
        HERE / name for name in PANEL_DIRECTORIES[PANEL_DIRECTORIES.index(panel.name) :]
    )
    calibration, observed, summary = corpus(ROOT, read_judgments=True, through=9, exclude=excluded)
    if {**summary, "judgments_sha256": sha256(bytes(observed)).hexdigest()} != previous["corpus"]:
        raise ValueError("The calibration corpus differs from the preceding comparison.")

    fresh: list[Example] = [
        (language, item.sentence) for language, run in runs.items() for item in run.items
    ]
    fingerprints = {name: sha256(bundle).hexdigest() for name, bundle in bundles.items()}
    if any(
        digest != previous["models"][name]["grammar_zip_sha256"]
        for name, digest in fingerprints.items()
    ):
        raise ValueError("Grammar bundles differ from the saved vocabulary comparison.")

    predictions = predict_bundles(bundles, calibration + fresh)
    coverage = predict_bundles(bundles, fresh, segmentability=True)
    frozen = {}
    count = len(calibration)
    for name, predicted in predictions.items():
        counts = iter(COUNTS.unpack(noise_code(calibration, predicted[:count], observed)))
        offset = 0
        rows = {}
        for language, run in runs.items():
            rows[language] = {
                "calibration_errors": next(counts),
                "calibration_judgments": next(counts),
                "predictions": {
                    item.id: {
                        "accepts": predicted[count + offset + index],
                        "segmentable": coverage[name][offset + index],
                    }
                    for index, item in enumerate(run.items)
                },
            }
            offset += len(run.items)
        frozen[name] = {"grammar_zip_sha256": fingerprints[name], "by_language": rows}

    write_json(
        panel / "predictions.json",
        {
            "calibration_corpus": previous["corpus"],
            "manifest_sha256": {
                language: sha256((panel / language / "manifest.json").read_bytes()).hexdigest()
                for language in runs
            },
            "models": frozen,
        },
    )


def report(panel: Path, runs: dict[Language, Run]) -> dict:
    frozen = read_json(panel / "predictions.json")
    answers = {}
    source_ids = set()
    for language, run in runs.items():
        directory = panel / language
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
    parser.add_argument("--panel", type=int, choices=(2, 3), default=2)
    args = parser.parse_args()
    panel = HERE / PANEL_DIRECTORIES[args.panel - 1]
    languages = cast("tuple[Language, ...]", LANGUAGES)
    runs = {language: Run.load(panel / language) for language in languages}
    if args.freeze:
        freeze(panel, runs)
    else:
        print(json.dumps(report(panel, runs), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
