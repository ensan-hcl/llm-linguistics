import argparse
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tarfile import open as open_tar
from tempfile import TemporaryDirectory

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, predict
from workspace.compare_mdl import ROOT, Theory, corpus

from .grammar import Grammar
from .report import EXP9, HERE, LANGUAGES, grammar_probabilities, noise_code, score_model
from .sample import PANEL_DIRECTORIES

CLOSED_REVISION = "5e67f2c1229df8ed5f69411f529d3e8a78709a29"
FIRST_EXPANSION_REVISION = "ee926ae16768e5256f20f7322470d8697a59f98d"
SECOND_EXPANSION_REVISION = "b9248bca33bf998527bfac40b6c1286a3496a69d"
SHARDS = 4


def closed_bundle(root: Path) -> bytes:
    expansion_files = {
        "exp_9/vocabulary.py",
        "exp_9/vocabulary_data/en.json",
        "exp_9/vocabulary_data/ja.json",
    }
    previous = Theory(
        EXP9.entrypoints,
        {
            key: tuple(path for path in files if path not in expansion_files)
            for key, files in EXP9.components.items()
        },
    )
    return archived_bundle(root, CLOSED_REVISION, previous)


def archived_bundle(root: Path, revision: str, theory: Theory) -> bytes:
    archived = subprocess.check_output(["git", "archive", revision, "workspace/exp_9"], cwd=root)
    with TemporaryDirectory(prefix="llm-linguistics-exp9-") as directory:
        with open_tar(fileobj=BytesIO(archived)) as archive:
            archive.extractall(directory, filter="data")
        return theory.bundle(Path(directory))


def predict_bundles(
    bundles: dict[str, bytes], examples: list[Example], *, segmentability: bool = False
) -> dict[str, list[bool]]:
    unique = list(dict.fromkeys(examples))
    partitions = [unique[offset::SHARDS] for offset in range(SHARDS)]

    def score_shard(job: tuple[str, list[Example]]) -> tuple[str, dict[Example, bool]]:
        name, shard = job
        return name, dict(
            zip(shard, predict(bundles[name], shard, segmentability=segmentability), strict=True)
        )

    jobs = [(name, shard) for name in bundles for shard in partitions]
    by_example: dict[str, dict[Example, bool]] = {name: {} for name in bundles}
    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
        for name, predictions in executor.map(score_shard, jobs):
            by_example[name].update(predictions)
    return {
        name: [predictions[example] for example in examples]
        for name, predictions in by_example.items()
    }


def report(root: Path) -> dict:
    here = root / HERE.relative_to(ROOT)
    exclusions = tuple(here / directory for directory in PANEL_DIRECTORIES[1:])
    examples, observed, summary = corpus(root, read_judgments=True, through=9, exclude=exclusions)
    legacy_examples, _, _ = corpus(root, read_judgments=False, through=8)
    if examples[: len(legacy_examples)] != legacy_examples:
        raise ValueError("The earlier examples must form the prefix of the comparison corpus.")
    unique = list(dict.fromkeys(examples))
    bundles = {"closed": closed_bundle(root), "expanded": EXP9.bundle(root)}
    models = {
        mode: {language: Grammar(language, mode) for language in LANGUAGES}
        for mode in ("closed", "expanded")
    }
    for language in LANGUAGES:
        closed, expanded = (models[name][language] for name in bundles)
        if closed.rules != expanded.rules or any(
            not forms <= expanded.lexicon[category] for category, forms in closed.lexicon.items()
        ):
            raise ValueError(
                f"The {language} extension must preserve rules and old lexical entries."
            )
    covered = {
        mode: {example for example in unique if grammars[example[0]].segmentable(example[1])}
        for mode, grammars in models.items()
    }
    predicted = predict_bundles(bundles, examples)
    result = {}
    for mode, bundle in bundles.items():
        predictions = predicted[mode]
        noise = noise_code(examples, predictions, observed)
        probabilities = grammar_probabilities(noise, examples, predictions)
        segments = {}
        for segment, indices in (
            ("all", range(len(examples))),
            ("legacy", range(len(legacy_examples))),
            ("random_panel", range(len(legacy_examples), len(examples))),
        ):
            languages: dict[str, Counter[str]] = {language: Counter() for language in LANGUAGES}
            for i in indices:
                example = examples[i]
                languages[example[0]].update(
                    judgments=1,
                    covered=example in covered[mode],
                    matches=predictions[i] == observed[i],
                )
            segments[segment] = {
                "by_language": {language: dict(stats) for language, stats in languages.items()},
                **score_model(
                    0, [probabilities[i] for i in indices], [observed[i] for i in indices]
                ),
            }
        result[mode] = {
            "lexical_entries": {
                language: sum(map(len, grammar.lexicon.values()))
                for language, grammar in models[mode].items()
            },
            "grammar_zip_bytes": len(bundle),
            "grammar_zip_sha256": sha256(bundle).hexdigest(),
            "noise_parameter_bytes": len(noise),
            **score_model(len(bundle) + len(noise), probabilities, observed),
            "segments": segments,
        }
    return {
        "closed_revision": CLOSED_REVISION,
        "corpus": {**summary, "judgments_sha256": sha256(bytes(observed)).hexdigest()},
        "expanded_vocabulary_source": "exp9 panel texts and dictionary entries",
        "models": result,
    }


def expansion_report(root: Path, panel_number: int) -> dict:
    here = root / HERE.relative_to(ROOT)
    panel = here / PANEL_DIRECTORIES[panel_number - 1]
    later_panels = tuple(here / directory for directory in PANEL_DIRECTORIES[panel_number:])
    examples, observed, summary = corpus(root, read_judgments=True, through=9, exclude=later_panels)
    original, _, _ = corpus(root, read_judgments=False, through=9, exclude=(panel, *later_panels))
    original_slots = set(original)
    calibration = [i for i, example in enumerate(examples) if example in original_slots]
    added = [i for i, example in enumerate(examples) if example not in original_slots]
    frozen = read_json(panel / "results.json")
    second = archived_bundle(root, SECOND_EXPANSION_REVISION, EXP9)
    if panel_number == 2:
        revision = FIRST_EXPANSION_REVISION
        previous_name, current_name = "first_expansion", "second_expansion"
        frozen_name = "expanded"
        panel_key = "second_panel"
        previous = read_json(here / "vocabulary_results.json")["models"]["expanded"]
        bundles = {previous_name: archived_bundle(root, revision, EXP9), current_name: second}
    else:
        revision = SECOND_EXPANSION_REVISION
        previous_name, current_name = "second_expansion", "third_expansion"
        frozen_name = previous_name
        panel_key = "third_panel"
        previous = read_json(here / "second_expansion_results.json")["models"][previous_name]
        bundles = {previous_name: second, current_name: EXP9.bundle(root)}
    if len(calibration) != frozen["calibration_judgments"] or len(added) != 500:
        raise ValueError("Expected the original observations and the independent 500 judgments.")

    bundle_hashes = {name: sha256(bundle).hexdigest() for name, bundle in bundles.items()}
    if bundle_hashes[previous_name] != previous["grammar_zip_sha256"]:
        raise ValueError("The archived expansion differs from its recorded bundle.")

    predictions = predict_bundles(bundles, examples)
    current_coverage = predict_bundles(
        {current_name: bundles[current_name]}, [examples[i] for i in added], segmentability=True
    )[current_name]
    covered_indices = {i for i, covered in zip(added, current_coverage, strict=True) if covered}
    models = {}
    for name, predicted in predictions.items():
        calibrated_noise = noise_code(
            [examples[i] for i in calibration],
            [predicted[i] for i in calibration],
            [observed[i] for i in calibration],
        )
        calibrated_probabilities = grammar_probabilities(calibrated_noise, examples, predicted)
        by_language = {}
        for language in LANGUAGES:
            indices = [i for i in added if examples[i][0] == language]
            answer = score_model(
                0, [calibrated_probabilities[i] for i in indices], [observed[i] for i in indices]
            )
            matches = sum(predicted[i] == observed[i] for i in indices)
            if name == previous_name:
                recorded = frozen["models"][frozen_name]["by_language"][language]
                if (
                    answer["answer_bits"] != recorded["answer_bits"]
                    or matches != recorded["matches"]
                ):
                    raise ValueError(f"The archived expansion must reproduce its {language} score.")
                covered = recorded["segmentable"]
            else:
                covered = sum(i in covered_indices for i in indices)
            by_language[language] = {
                "judgments": len(indices),
                "matches": matches,
                "segmentable": covered,
                "answer_bits": answer["answer_bits"],
                "answer_bits_per_judgment": round(answer["answer_bits"] / len(indices), 6),
            }
        new_panel = score_model(
            0, [calibrated_probabilities[i] for i in added], [observed[i] for i in added]
        )
        noise = noise_code(examples, predicted, observed)
        bundle = bundles[name]
        models[name] = {
            "grammar_zip_sha256": bundle_hashes[name],
            "grammar_zip_bytes": len(bundle),
            "all_matches": sum(a == b for a, b in zip(predicted, observed, strict=True)),
            "all_observations": score_model(
                len(bundle) + len(noise),
                grammar_probabilities(noise, examples, predicted),
                observed,
            ),
            panel_key: {
                "judgments": len(added),
                "matches": sum(row["matches"] for row in by_language.values()),
                "segmentable": sum(row["segmentable"] for row in by_language.values()),
                "answer_bits": new_panel["answer_bits"],
                "answer_bits_per_judgment": round(new_panel["answer_bits"] / len(added), 6),
                "by_language": by_language,
            },
        }
    return {
        f"{previous_name}_revision": revision,
        "calibration_judgments": len(calibration),
        "corpus": {**summary, "judgments_sha256": sha256(bytes(observed)).hexdigest()},
        "models": models,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare exp9 vocabulary profiles.")
    expansions = parser.add_mutually_exclusive_group()
    expansions.add_argument("--second-expansion", action="store_true")
    expansions.add_argument("--third-expansion", action="store_true")
    args = parser.parse_args()
    panel_number = 3 if args.third_expansion else 2 if args.second_expansion else None
    result = expansion_report(ROOT, panel_number) if panel_number is not None else report(ROOT)
    print(json.dumps(result, ensure_ascii=False, indent=2))
