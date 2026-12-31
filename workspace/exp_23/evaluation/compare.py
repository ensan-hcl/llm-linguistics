from collections.abc import Sequence
from hashlib import sha256
from io import BytesIO
from math import fsum, log2
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.mdl import Example, predict

from ..model.unified.syntax import compile_rules
from .archive import ROOT, compact, fit_repairs, package, sources
from .classifier import fit_weights, guarded_filter, raw_files
from .observations import LANGUAGES, Corpus, through_exp22

GRAMMARS = {
    "separate": (("bilingual", "mandarin", "separate.py", "repairs.py"), "separate", "Separate"),
    "preserved": (
        ("bilingual", "mandarin", "separate.py", "repairs.py"),
        "separate",
        "Separate",
    ),
    "unified": (
        (
            "unified",
            "bilingual/__init__.py",
            "bilingual/storage.py",
            "bilingual/text.py",
            "bilingual/en.bin",
            "mandarin/__init__.py",
            "mandarin/lexicon.py",
            "repairs.py",
        ),
        "unified.grammar",
        "Unified",
    ),
}

GRAMMARS["coverage"] = (
    (
        *GRAMMARS["unified"][0],
        "bilingual/frames.py",
        "bilingual/english_lexicon.py",
        "bilingual/japanese.py",
        "bilingual/nominal.py",
        "bilingual/polarity.py",
    ),
    "unified.coverage",
    "CoverageUnified",
)


def errors(corpus: Corpus, predictions: Sequence[bool]) -> set[Example]:
    return {
        key
        for (key, votes), output in zip(corpus.counts.items(), predictions, strict=True)
        if len(votes) == 1 and not votes[output]
    }


def measure(
    corpus: Corpus,
    archive: bytes,
    unfitted: bytes,
    base: Sequence[bool],
    keys: set[Example],
    answers: Sequence[bool],
) -> dict:
    residual = []
    by_language = {
        lang: {"unanimous_texts": 0, "structurally_correct": 0, "overaccept": 0, "underaccept": 0}
        for lang in LANGUAGES
    }
    for (key, votes), output, original in zip(corpus.counts.items(), answers, base, strict=True):
        if type(output) is not bool or not votes[output]:
            raise ValueError(f"The repaired archive misses an observation at {key!r}.")
        if len(votes) == 2:
            residual.append(-log2(votes[output] / votes.total()))
        else:
            group = by_language[key[0]]
            group["unanimous_texts"] += 1
            group["structurally_correct"] += bool(votes[original])
            if not votes[original]:
                group["overaccept" if original else "underaccept"] += 1
    bits = fsum(residual)
    with ZipFile(BytesIO(archive)) as zipped:
        lexicon = {
            name: zipped.getinfo(name).compress_size
            for name in zipped.namelist()
            if name.endswith(("/en.bin", "/mandarin/lexicon.py", "/weights.bin"))
        }
        repairs = {
            name: zipped.getinfo(name).compress_size
            for name in zipped.namelist()
            if name.endswith(("/repairs.bin", "/filter.bin", "/vetoes.json"))
        }
    return {
        "archive_sha256": sha256(archive).hexdigest(),
        "zip_bytes": len(archive),
        "unrepaired_zip_bytes": len(unfitted),
        "lexicon_and_weights_member_bytes": lexicon,
        "repair_member_bytes": repairs,
        "mixed_residual_bits": round(bits, 6),
        "mdl_bytes": round(len(archive) + bits / 8, 6),
        "repairs": len(keys),
        "by_language": by_language,
    }


def frozen_structural_sources(name: str) -> dict[str, bytes]:
    # Keep the controls as shipped, apart from the corpus-dependent repair payload.
    with ZipFile(ROOT / "archives" / f"{name}.zip") as archive:
        return {
            member.removeprefix("theory/"): archive.read(member)
            for member in archive.namelist()
            if member.startswith("theory/") and member != "theory/repairs.bin"
        }


def grammar_files(name: str) -> tuple[dict[str, bytes], str, str]:
    paths, module, factory = GRAMMARS["unified" if name == "expanded" else name]
    control = "unified" if name == "expanded" else name
    files = (
        frozen_structural_sources(control)
        if control in {"separate", "preserved", "coverage", "unified"}
        else sources(paths)
    )
    if name != "coverage":
        files.pop("unified/coverage.py", None)
    if name == "expanded":
        for member in ("unified/syntax.py", "unified/profiles.py"):
            del files[member]
        files["unified/productions.py"] = b"""import json
from functools import cache
from pathlib import Path

@cache
def compile_rules(language):
    rules = json.loads(Path(__file__).with_name("rules.json").read_bytes())[language]
    return {head: [tuple(rule) for rule in alternatives] for head, alternatives in rules.items()}
"""
        files["unified/rules.json"] = compact({lang: compile_rules(lang) for lang in LANGUAGES})
    return files, module, factory


def evaluate_model(
    corpus: Corpus,
    name: str,
    files: dict[str, bytes],
    module: str,
    factory: str,
    output: Path,
    *,
    include_guard: bool = True,
    expected_base: Sequence[bool] | None = None,
) -> tuple[dict, set[Example], list[bool]]:
    examples = list(corpus.counts)
    unfitted = package(files, module, factory)
    base = predict(unfitted, examples)
    if expected_base is not None and base != expected_base:
        raise ValueError("Incremental integration changed an existing grammatical decision.")
    keys = errors(corpus, base)
    exact = fit_repairs(files, module, factory, keys)
    answers = predict(exact, examples)
    (output / f"{name}.zip").write_bytes(exact)
    reports = {name: measure(corpus, exact, unfitted, base, keys, answers)}
    if include_guard:
        filtered, details = guarded_filter(files, module, factory, examples, keys)
        filtered_answers = predict(filtered, examples)
        if filtered_answers != answers:
            raise ValueError(f"Fingerprint vetoes altered an observed prediction for {name}.")
        guarded_name = f"{name.removesuffix('_exact')}_fingerprint"
        (output / f"{guarded_name}.zip").write_bytes(filtered)
        reports[guarded_name] = measure(
            corpus, filtered, unfitted, base, keys, filtered_answers
        ) | {"guard": details}
    return reports, keys, base


def transition(before: set[Example], after: set[Example]) -> dict:
    result = {}
    for language in LANGUAGES:
        recovered = sorted(text for lang, text in before - after if lang == language)
        introduced = sorted(text for lang, text in after - before if lang == language)
        result[language] = {
            "fixed": len(recovered),
            "introduced": len(introduced),
            "fixed_examples": recovered[:8],
            "introduced_examples": introduced[:8],
        }
    return result


def compare(output: Path, only: str | None = None) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    corpus = through_exp22()
    results = {}
    keys = {}
    predictions = {}
    preserved_check = None
    for name in (*GRAMMARS, "expanded"):
        if only is not None and only != name:
            continue
        original = None
        if name == "preserved":
            original = predictions.get("separate")
            if original is None:
                original = predict(package(*grammar_files("separate")), list(corpus.counts))
        reports, keys[name], predictions[name] = evaluate_model(
            corpus,
            name,
            *grammar_files(name),
            output,
            include_guard=name != "expanded",
            expected_base=original,
        )
        if original is not None:
            preserved_check = {"texts": len(original), "differences": 0}
        results.update(reports)
    if (
        "expanded" in keys
        and "unified" in keys
        and predictions["expanded"] != predictions["unified"]
    ):
        raise ValueError("Expanded rule tables changed decisions of the shared compiler.")
    if only in {None, "classifier"}:
        weights, selection = fit_weights(corpus.counts)
        reports, keys["classifier_exact"], _ = evaluate_model(
            corpus,
            "classifier_exact",
            raw_files(weights),
            "classifier.exact",
            "ExactClassifier",
            output,
        )
        reports["classifier_exact"]["fit"] = selection
        results.update(reports)
    return {
        "observations_sha256": corpus.digest,
        "corpus": corpus.size,
        "sources": corpus.sources,
        "models": results,
        "preserved_vs_separate": preserved_check,
        "separate_to_unified": (
            transition(keys["separate"], keys["unified"])
            if "separate" in keys and "unified" in keys
            else None
        ),
    }
