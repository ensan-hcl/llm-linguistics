import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tarfile import open as open_tar
from tempfile import TemporaryDirectory

from llm_linguistics.mdl import Example, predict
from workspace.compare_mdl import ROOT, Theory, corpus

from .grammar import Grammar
from .report import EXP9, LANGUAGES, grammar_probabilities, noise_code, score_model

CLOSED_REVISION = "5e67f2c1229df8ed5f69411f529d3e8a78709a29"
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
    archived = subprocess.check_output(
        ["git", "archive", CLOSED_REVISION, "workspace/exp_9"], cwd=root
    )
    with TemporaryDirectory(prefix="llm-linguistics-closed-") as directory:
        with open_tar(fileobj=BytesIO(archived)) as archive:
            archive.extractall(directory, filter="data")
        return previous.bundle(Path(directory))


def predict_bundles(bundles: dict[str, bytes], examples: list[Example]) -> dict[str, list[bool]]:
    unique = list(dict.fromkeys(examples))
    partitions = [unique[offset::SHARDS] for offset in range(SHARDS)]

    def score_shard(job: tuple[str, list[Example]]) -> tuple[str, dict[Example, bool]]:
        name, shard = job
        return name, dict(zip(shard, predict(bundles[name], shard), strict=True))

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
    examples, observed, summary = corpus(root, read_judgments=True, through=9)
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
        "expanded_vocabulary_source": "500 exp9 random-panel texts and dictionary entries",
        "models": result,
    }


if __name__ == "__main__":
    print(json.dumps(report(ROOT), ensure_ascii=False, indent=2))
