import json
from collections import Counter, defaultdict
from functools import cache
from io import BytesIO
from math import fsum, log2
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from llm_linguistics.mdl import ENTRYPOINTS_FILE, pack_theory, predict

from .baselines import fit_classifier, fit_indexed
from .compression import encode_groups
from .grammar import Grammar
from .patterns import Feature, surface_features

HERE = Path(__file__).resolve().parent
FILES = ("__init__.py", "grammar.py", "english.py", "japanese.py", "storage.py", "en.bin", "ja.bin")
STATIC_MODEL = Grammar()
Counts = dict[str, Counter[bool]]
Rule = tuple[Feature, bool]


def serialized(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def archive(replacements: dict[str, bytes], factory: str = "grammar") -> bytes:
    with TemporaryDirectory(prefix="exp15-grammar-") as directory:
        root = Path(directory)
        subdir = root / "exp14"
        subdir.mkdir()
        for name in FILES:
            (subdir / name).write_bytes((HERE / name).read_bytes())
        for name, data in replacements.items():
            (subdir / name).write_bytes(data)
        return pack_theory(
            root,
            [f"exp14/{path.name}" for path in subdir.iterdir()],
            {"text": (f"exp14.{factory}", "Grammar")},
        )


@cache
def original(text: str) -> bool:
    return STATIC_MODEL.base(text)


def patched_bundle(theory: bytes, exceptions: list[str]) -> bytes:
    if not exceptions:
        return theory
    with TemporaryDirectory(prefix="exp15-holdout-") as directory:
        root = Path(directory)
        with ZipFile(BytesIO(theory)) as packed:
            paths = [name for name in packed.namelist() if name != ENTRYPOINTS_FILE]
            packed.extractall(root)
        entries = json.loads((root / ENTRYPOINTS_FILE).read_bytes())
        (root / "holdout_repair.py").write_bytes((HERE / "repair.py").read_bytes())
        (root / "holdout.json").write_bytes(serialized([entries, sorted(exceptions)]))
        return pack_theory(
            root,
            [*paths, "holdout_repair.py", "holdout.json"],
            {"text": ("holdout_repair", "Grammar")},
        )


def induce(hard: dict[str, bool], base: dict[str, bool]) -> list[Rule]:
    matches: dict[Feature, set[str]] = defaultdict(set)
    for text in hard:
        for feature in surface_features(text):
            matches[feature].add(text)
    remaining = set(hard)
    misses = {text for text in hard if base[text] != hard[text]}
    size = {text: len(text.encode()) for text in hard}
    candidates = [
        (feature, texts, answer)
        for feature, texts in sorted(matches.items())
        if len(texts & misses) >= 3
        for answer in (False, True)
        if sum(hard[text] == answer for text in texts & misses) >= 3
    ]
    rules: list[Rule] = []
    for _ in range(64):
        best = None
        for feature, texts, answer in candidates:
            affected = texts & remaining
            fixed = [text for text in affected & misses if hard[text] == answer]
            if len(fixed) < 3:
                continue
            broken = [text for text in affected - misses if hard[text] != answer]
            gain = sum(size[text] for text in fixed) - sum(size[text] for text in broken)
            gain -= len(serialized([feature, answer])) * 2
            if gain > 0 and (best is None or gain > best[0]):
                best = gain, feature, answer, affected
        if best is None:
            break
        _, feature, answer, affected = best
        rules.append((feature, answer))
        remaining.difference_update(affected)
    return rules


def bundle_structure(hard: dict[str, bool], base: dict[str, bool], rules: list[Rule]) -> bytes:
    exceptions = []
    for text, answer in hard.items():
        selected = next(
            (value for feature, value in rules if feature in surface_features(text)),
            base[text],
        )
        if selected != answer:
            exceptions.append(text)
    packed = {"flips.bin": encode_groups([exceptions], {}, thorough=False)}
    if not rules:
        return archive(packed)
    packed.update({name: (HERE / name).read_bytes() for name in ("learned.py", "patterns.py")})
    packed["patterns.json"] = serialized(rules)
    return archive(packed, "learned")


def observed_score(theory: bytes, counts: Counts, predictions: list[bool]) -> dict:
    missing = sum(
        not counts[text][answer] for text, answer in zip(counts, predictions, strict=True)
    )
    if missing:
        raise ValueError(f"The training model misses {missing} unanimous judgments.")
    bits = fsum(
        -log2(counts[text][answer] / counts[text].total())
        for text, answer in zip(counts, predictions, strict=True)
        if len(counts[text]) == 2
    )
    return {
        "theory_bytes": len(theory),
        "mixed_bits": round(bits, 6),
        "training_mdl_bytes": round(len(theory) + bits / 8, 6),
    }


def fit(counts: Counts) -> tuple[dict[str, bytes], dict]:
    hard = {text: next(iter(votes)) for text, votes in counts.items() if len(votes) == 1}
    base = {text: original(text) for text in hard}
    rules = induce(hard, base)
    texts = [("text", text) for text in counts]
    structural = []
    fixed_flips = STATIC_MODEL.flips ^ {
        text
        for text, answer in hard.items()
        if (base[text] ^ (text in STATIC_MODEL.flips)) != answer
    }
    repaired = archive({"flips.bin": encode_groups([list(fixed_flips)], {}, thorough=False)})
    for candidate in ([], rules[: len(rules) // 2], rules):
        if any(n == len(candidate) for n, _, _ in structural):
            continue
        model = bundle_structure(hard, base, candidate)
        score = observed_score(model, counts, predict(model, texts))
        structural.append((len(candidate), model, score))
    best_rule_count, best, score = min(structural, key=lambda row: row[2]["training_mdl_bytes"])
    _, table = fit_indexed.indexed_rules({text: int(hard.get(text) is False) for text in counts})
    weights, repairs, vetoes, _ = fit_classifier.fit(counts)
    bundles = {
        "exp15": best,
        "exp14_literal": repaired,
        "exp11_indexed": fit_indexed.bundle(table),
        "exp12_classifier": fit_classifier.bundle(weights, repairs, vetoes),
    }
    reports = {
        name: observed_score(theory, counts, predict(theory, texts))
        for name, theory in bundles.items()
        if name != "exp15"
    }
    reports["exp15"] = {
        **score,
        "general_rules": best_rule_count,
        "structural_candidates": [
            {"general_rules": count, **summary} for count, _, summary in structural
        ],
    }
    return bundles, reports
