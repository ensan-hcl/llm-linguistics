import argparse
import json
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run
from llm_linguistics.mdl import (
    ENTRYPOINTS_FILE,
    Entrypoints,
    Example,
    apply_corrections,
    encode_corrections,
    pack_theory,
    predict,
)

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Theory:
    entrypoints: Entrypoints
    components: dict[str, tuple[str, ...]]

    def bundle(self, root: Path) -> bytes:
        files = [f"workspace/{path}" for paths in self.components.values() for path in paths]
        return pack_theory(root, files, self.entrypoints)

    def breakdown(self, bundle: bytes) -> dict[str, int]:
        with ZipFile(BytesIO(bundle)) as archive:
            sizes = {
                name: sum(archive.getinfo(f"workspace/{path}").compress_size for path in paths)
                for name, paths in self.components.items()
            }
            sizes["entrypoints"] = archive.getinfo(ENTRYPOINTS_FILE).compress_size
        return {**sizes, "zip_framing": len(bundle) - sum(sizes.values())}


THEORIES = {
    "exp5+exp7": Theory(
        entrypoints={
            "ja": ("workspace.exp_5.grammar", "Grammar"),
            "en": ("workspace.exp_7.grammar", "Grammar"),
        },
        components={
            "grammar": ("exp_5/phrases.cfg", "exp_7/active.json"),
            "lexicon": (
                "exp_5/lexicon/__init__.py",
                "exp_5/lexicon/inventory.py",
                "exp_5/lexicon/morphology.py",
                "exp_7/lexicon.py",
            ),
            "code": (
                "exp_5/__init__.py",
                "exp_5/grammar.py",
                "exp_5/syntax.py",
                "exp_7/__init__.py",
                "exp_7/grammar.py",
                "exp_7/experiments/__init__.py",
                "exp_7/experiments/extensions.py",
                "exp_7/experiments/clausal_proposals.py",
                "exp_7/experiments/complement_proposals.py",
                "exp_7/experiments/nominal_proposals.py",
                "exp_7/experiments/parallel_proposals.py",
            ),
        },
    ),
    "exp8": Theory(
        entrypoints={
            language: ("workspace.exp_8.grammar", "Grammar", language) for language in ("ja", "en")
        },
        components={
            "grammar": ("exp_8/japanese/phrases.cfg", "exp_8/english/phrases.cfg"),
            "lexicon": (
                "exp_8/japanese/inventory.py",
                "exp_8/japanese/morphology.py",
                "exp_8/english/lexicon.py",
            ),
            "code": (
                "exp_8/__init__.py",
                "exp_8/grammar.py",
                "exp_8/syntax.py",
                "exp_8/japanese/__init__.py",
                "exp_8/japanese/syntax.py",
                "exp_8/english/__init__.py",
                "exp_8/english/syntax.py",
            ),
        },
    ),
}


def corpus(
    root: Path,
    *,
    read_judgments: bool,
    through: int | None = None,
    exclude: tuple[Path, ...] = (),
) -> tuple[list[Example], list[bool], dict]:
    manifests = sorted(
        path
        for path in (root / "workspace").glob("exp_*/**/manifest.json")
        if not any(path.is_relative_to(directory) for directory in exclude)
    )
    examples: list[Example] = []
    observed: list[bool] = []
    responses_count = 0
    by_experiment: Counter[str] = Counter()
    if through is not None:
        manifests = [
            path
            for path in manifests
            if int(path.relative_to(root / "workspace").parts[0].removeprefix("exp_")) <= through
        ]
    for path in manifests:
        run = Run.load(path.parent)
        sentences = {item.id: item.sentence for item in run.items}
        responses_count += len(run.requests)
        if read_judgments:
            responses = load_responses(path.parent, run)
            if len(responses) != len(run.requests):
                raise ValueError(f"Incomplete responses in {path.parent}")
            for request, response in zip(run.requests, responses, strict=True):
                observed.extend(response.answers[key] for key in request.item_ids)
        panel = [
            (run.language, sentences[key]) for request in run.requests for key in request.item_ids
        ]
        examples.extend(panel)
        by_experiment[path.relative_to(root / "workspace").parts[0]] += len(panel)
    if not examples:
        raise ValueError("No judgment slots found.")
    return (
        examples,
        observed,
        {
            "runs": len(manifests),
            "responses": responses_count,
            "judgments": len(examples),
            "distinct_sentences": len(set(examples)),
            "judgments_by_language": dict(Counter(language for language, _ in examples)),
            "judgments_by_experiment": dict(by_experiment),
            "example_slots_sha256": sha256(
                json.dumps(examples, ensure_ascii=False).encode()
            ).hexdigest(),
        },
    )


def direct_baseline(observed: list[bool], bundles: Path | None = None) -> dict:
    zeroes = [False] * len(observed)
    encoded = encode_corrections(zeroes, observed)
    if apply_corrections(zeroes, encoded) != observed:
        raise ValueError("Direct compression did not reconstruct the observations.")
    if bundles is not None:
        (bundles / "direct.judgments.zlib").write_bytes(encoded)
    return {
        "theory_bytes": 0,
        "judgments_bytes": len(encoded),
        "total_bits": 8 * len(encoded),
        "compressed_judgments_sha256": sha256(encoded).hexdigest(),
    }


def compare(root: Path, bundles: Path | None = None) -> dict:
    examples, observed, summary = corpus(root, read_judgments=True)

    def score(entry: tuple[str, Theory]) -> tuple[str, dict, list[bool]]:
        name, theory = entry
        bundle = theory.bundle(root)
        predictions = predict(bundle, examples)
        corrections = encode_corrections(predictions, observed)
        if apply_corrections(predictions, corrections) != observed:
            raise ValueError(f"{name} did not reconstruct the observations.")
        if bundles is not None:
            (bundles / f"{name}.zip").write_bytes(bundle)
            (bundles / f"{name}.xor.zlib").write_bytes(corrections)
        mismatches = Counter(dict.fromkeys(summary["judgments_by_language"], 0))
        for (language, _), predicted, actual in zip(examples, predictions, observed, strict=True):
            mismatches[language] += predicted != actual
        return (
            name,
            {
                "theory_components_bytes": theory.breakdown(bundle),
                "theory_bytes": len(bundle),
                "corrections_bytes": len(corrections),
                "total_bits": 8 * (len(bundle) + len(corrections)),
                "mismatches_by_language": dict(mismatches),
                "theory_sha256": sha256(bundle).hexdigest(),
                "corrections_sha256": sha256(corrections).hexdigest(),
            },
            predictions,
        )

    if bundles is not None:
        bundles.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=len(THEORIES)) as executor:
        results = list(executor.map(score, THEORIES.items()))
    return {
        "coding": {
            "theory": "ZIP/Deflate-9",
            "corrections": "packed XOR/zlib-9",
            "zlib_version": zlib.ZLIB_RUNTIME_VERSION,
        },
        "corpus": {**summary, "judgments_sha256": sha256(bytes(observed)).hexdigest()},
        "direct_baseline": direct_baseline(observed, bundles),
        "theories": {name: result for name, result, _ in results},
        "prediction_disagreements": sum(
            left != right for left, right in zip(results[0][2], results[1][2], strict=True)
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare lossless MDL on all saved judgments.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--bundles", type=Path, help="Write the scored files to a new directory.")
    mode.add_argument("--decode", nargs=2, type=Path, metavar=("THEORY_ZIP", "CORRECTIONS"))
    args = parser.parse_args()
    if args.decode:
        theory, corrections = args.decode
        examples, _, _ = corpus(ROOT, read_judgments=False)
        result = apply_corrections(predict(theory.read_bytes(), examples), corrections.read_bytes())
    else:
        result = compare(ROOT, args.bundles)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
