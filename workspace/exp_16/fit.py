import json
from collections import Counter, defaultdict
from copy import copy
from functools import cache, lru_cache
from hashlib import sha256
from io import BytesIO
from math import fsum, log2
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from types import ModuleType
from zipfile import ZipFile

from llm_linguistics.mdl import ENTRYPOINTS_FILE, pack_theory, predict

from .compression import encode_groups
from .directions import IncompatibleRevision, edit_for, expand_source
from .proposals import FAMILIES, GRAMMATICAL, Edit, language, lexical_edits, operation_language
from .resource_options import FIRST_RESOURCE_CYCLE, mode, path_for, programs
from .seed.english import English
from .seed.japanese import Japanese
from .seed.learned import Grammar
from .seed.patterns import Feature
from .seed.revised import Operation, RevisedEnglish, RevisedJapanese
from .seed.storage import read_english, read_groups
from .source_edits import english_source, japanese_source

HERE = Path(__file__).resolve().parent
SEED_HASH = "0c8a65a2a4e49a7a4612c872abaf5aee02af7963dea73c7f4bfbacbef7631886"
ENTRY = {"text": ("exp14.learned", "Grammar")}
REVISED_ENTRY = {"text": ("exp14.revised", "Grammar")}
Counts = dict[str, Counter[bool]]
Program = tuple[Edit, ...]
Row = tuple[str, bool, bool]


def serialized(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def entries(program: Program) -> tuple[Operation, ...]:
    return tuple(dict.fromkeys(op for edit in program for op in edit.operations))


def encode_program(program: Program) -> list[dict]:
    return [
        {"name": edit.name, "family": edit.family, "operations": edit.operations}
        for edit in program
    ]


def decode_program(data: list[dict]) -> Program:
    return tuple(
        Edit(row["name"], row["family"], tuple(tuple(op) for op in row["operations"]))
        for row in data
    )


def seed_bundle() -> bytes:
    bundle = (HERE / "seed.zip").read_bytes()
    if digest(bundle) != SEED_HASH:
        raise ValueError("The exp15 seed archive changed.")
    with ZipFile(BytesIO(bundle)) as zipfile:
        for name in zipfile.namelist():
            if name == ENTRYPOINTS_FILE:
                continue
            if zipfile.read(name) != (HERE / "seed" / Path(name).name).read_bytes():
                raise ValueError(f"The copied seed file changed: {name}")
    return bundle


@cache
def resource(language: str, name: str) -> bytes:
    path = path_for(language, name)
    expected = json.loads((path.parent / "design.json").read_bytes())["members"][path.name][
        "sha256"
    ]
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"The lexical resource changed: {path.name}.")
    return raw


@cache
def english_resource(name: str) -> English:
    resource("en", name)
    return English(read_english(path_for("en", name)))


@cache
def japanese_resource(name: str) -> Japanese:
    resource("ja", name)
    (na, i), _ = read_groups(path_for("ja", name))
    return Japanese(na, i)


def subset(
    rules: list[tuple[Feature, bool]], operations: tuple[Operation, ...]
) -> list[tuple[Feature, bool]]:
    selection = {
        op[1]: {int(index) for index in op[2:]} for op in operations if op[0] == "patterns_subset"
    }
    return [
        (feature, answer)
        for index, (feature, answer) in enumerate(rules)
        if feature[0] not in selection or index in selection[feature[0]]
    ]


def rendered_source(path: Path, lang: str, operations: tuple[Operation, ...]) -> str:
    edits = tuple(op for op in operations if op[0] not in {"source_edit", "patterns_subset"})
    source = english_source(path, edits) if lang == "en" else japanese_source(path, edits)
    return expand_source(source, operations)


def compiled_class(path: Path, lang: str, operations: tuple[Operation, ...]):
    module = ModuleType(f"workspace.exp_16.seed._{'english' if lang == 'en' else 'japanese'}")
    module.__package__ = "workspace.exp_16.seed"
    source = rendered_source(path, lang, operations)
    exec(compile(source, str(path), "exec"), module.__dict__)
    return getattr(module, "English" if lang == "en" else "Japanese")


def bundle(program: Program, flips: set[str]) -> bytes:
    with TemporaryDirectory(prefix="exp16-theory-") as directory:
        root = Path(directory)
        source = root / "exp14"
        source.mkdir()
        with ZipFile(BytesIO(seed_bundle())) as seed:
            for name in seed.namelist():
                if name not in (ENTRYPOINTS_FILE, "exp14/flips.bin"):
                    (root / name).write_bytes(seed.read(name))
        (source / "flips.bin").write_bytes(encode_groups([sorted(flips)], {}, thorough=False))
        files = [f"exp14/{path.name}" for path in source.iterdir()]
        if not program:
            return pack_theory(root, files, ENTRY)
        operations = entries(program)
        for language in ("en", "ja"):
            selected = mode(operations, language)
            if selected != "seed":
                (source / f"{language}.bin").write_bytes(resource(language, selected))
        parametric_paths = ["revisions.json", "revised.py"]
        (source / "revisions.json").write_bytes(serialized(operations))
        (source / "revised.py").write_bytes((HERE / "seed" / "revised.py").read_bytes())
        parametric = pack_theory(
            root, [*files, *(f"exp14/{name}" for name in parametric_paths)], REVISED_ENTRY
        )
        en_path, ja_path = source / "english.py", source / "japanese.py"
        english = tuple(op for op in operations if operation_language(op) == "en")
        japanese = tuple(op for op in operations if operation_language(op) == "ja")
        if english:
            en_path.write_text(rendered_source(en_path, "en", english), encoding="utf-8")
        if japanese:
            ja_path.write_text(rendered_source(ja_path, "ja", japanese), encoding="utf-8")
        authored = any(op[0] in {"source_edit", "patterns_subset"} for op in operations)
        if any(op[0] == "patterns_subset" for op in operations):
            patterns = source / "patterns.json"
            rules = [
                (tuple(feature), answer) for feature, answer in json.loads(patterns.read_bytes())
            ]
            patterns.write_bytes(serialized(subset(rules, operations)))
        expanded = pack_theory(root, files, ENTRY)
        return expanded if authored else min((expanded, parametric), key=len)


def patched_bundle(theory: bytes, exceptions: list[str]) -> bytes:
    if not exceptions:
        return theory
    with TemporaryDirectory(prefix="exp16-holdout-") as directory:
        root = Path(directory)
        with ZipFile(BytesIO(theory)) as packed:
            paths = [name for name in packed.namelist() if name != ENTRYPOINTS_FILE]
            packed.extractall(root)
        manifest = json.loads((root / ENTRYPOINTS_FILE).read_bytes())
        (root / "holdout_repair.py").write_bytes((HERE / "repair.py").read_bytes())
        (root / "holdout.json").write_bytes(serialized([manifest, sorted(exceptions)]))
        return pack_theory(
            root,
            [*paths, "holdout_repair.py", "holdout.json"],
            {"text": ("holdout_repair", "Grammar")},
        )


class Evaluator:
    def __init__(self) -> None:
        self.seed = Grammar()
        self.configuration = lru_cache(maxsize=128)(self._configuration)
        self.raw = lru_cache(maxsize=350_000)(self._raw)

    def _configuration(self, operations: tuple[Operation, ...]) -> Grammar:
        model = copy(self.seed)
        english = tuple(op for op in operations if operation_language(op) == "en")
        japanese = tuple(op for op in operations if operation_language(op) == "ja")
        if english:
            en_mode = mode(english, "en")
            seed = self.seed.english if en_mode == "seed" else english_resource(en_mode)
            if any(op[0] == "source_edit" for op in english):
                cls = compiled_class(HERE / "seed" / "english.py", "en", english)
                model.english = cls(seed.open)
            else:
                model.english = RevisedEnglish(seed, english)
        if japanese:
            ja_mode = mode(japanese, "ja")
            seed_ja = self.seed.japanese if ja_mode == "seed" else japanese_resource(ja_mode)
            if any(op[0] == "source_edit" for op in japanese):
                cls = compiled_class(HERE / "seed" / "japanese.py", "ja", japanese)
                model.japanese = cls(sorted(seed_ja.na), sorted(seed_ja.i))
            else:
                model.japanese = RevisedJapanese(seed_ja, japanese)
        model.rules = subset(model.rules, operations)
        return model

    def _raw(self, operations: tuple[Operation, ...], text: str) -> bool:
        return self.configuration(operations).base(text)

    def predict(self, program: Program, texts: list[str]) -> dict[str, bool]:
        parts = {
            lang: tuple(op for op in entries(program) if operation_language(op) == lang)
            for lang in ("en", "ja")
        }
        return {text: self.raw(parts[language(text)], text) for text in texts}


def flips_in(archive: bytes) -> set[str]:
    with TemporaryDirectory(prefix="exp16-flips-") as directory:
        path = Path(directory) / "flips.bin"
        with ZipFile(BytesIO(archive)) as zipped:
            path.write_bytes(zipped.read("exp14/flips.bin"))
        (flips,), _ = read_groups(path)
        return set(flips)


def fit_candidate(
    program: Program, base: dict[str, bool], counts: Counts
) -> tuple[bytes, set, dict]:
    flips = {text for text, labels in counts.items() if len(labels) == 1 and not labels[base[text]]}
    theory = bundle(program, flips)
    mixed = fsum(
        -log2(votes[base[text]] / votes.total())
        for text, votes in counts.items()
        if len(votes) == 2
    )
    return (
        theory,
        flips,
        {
            "theory_bytes": len(theory),
            "mixed_bits": round(mixed, 6),
            "training_mdl_bytes": round(len(theory) + mixed / 8, 6),
            "literal_keys": len(flips),
            "program": encode_program(program),
            "archive_sha256": digest(theory),
        },
    )


def verify(archive: bytes, counts: Counts, base: dict[str, bool], flips: set[str]) -> None:
    texts = list(counts)
    computed = predict(archive, [("text", text) for text in texts])
    for text, answer in zip(texts, computed, strict=True):
        if answer != (base[text] ^ (text in flips)):
            raise ValueError(f"The executable theory disagrees with its fit: {text!r}.")
        if not counts[text][answer]:
            raise ValueError(f"The archive misses an observation for {text!r}.")
    if flips_in(archive) != flips:
        raise ValueError("Unnecessary or missing literal keys in the archive.")


def applicable(edit: Edit, current: Program, evaluator: Evaluator) -> Program | None:
    have = set(entries(current))
    novel = tuple(op for op in edit.operations if op not in have)
    if not novel:
        return None
    grammar = evaluator.configuration(entries(current))
    for op, *args in novel:
        if op == "cfg_remove" and tuple(args[1].split()) not in grammar.english.rules[args[0]]:
            return None
        if (
            op in ("en_tag", "en_untag")
            and (("en_untag" if op == "en_tag" else "en_tag"), *args) in have
        ):
            return None
        if op in ("ja_na", "ja_i") and (("ja_i" if op == "ja_na" else "ja_na"), *args) in have:
            return None
    return (*current, Edit(edit.name, edit.family, novel))


def propose(
    evaluator: Evaluator,
    current: Program,
    counts: Counts,
    feedback: list[Row],
    cycle: int,
    baseline: dict[str, bool],
) -> tuple[dict[str, Program], dict]:
    recent = {text: expected for text, expected, _ in feedback}
    raw_misses = [(text, label) for text, label in recent.items() if label != baseline[text]]
    historical_errors = [
        (text, expected) for text, expected, predicted in feedback if expected != predicted
    ]
    panel = dict(recent)
    older = [text for text, votes in counts.items() if text not in recent and len(votes) == 1]
    rng = Random(160100 + cycle)
    extra = rng.sample(older, 70)
    panel.update({text: next(iter(counts[text])) for text in extra})
    strata: dict[tuple[str, bool], list[str]] = defaultdict(list)
    for text in older:
        label = next(iter(counts[text]))
        if label != baseline[text]:
            strata[language(text), label].append(text)
    past_errors = [
        (text, label)
        for (_, label), errors in sorted(strata.items())
        for text in rng.sample(errors, min(32, len(errors)))
    ]
    panel.update(past_errors)
    hypothesis_examples = raw_misses + past_errors
    base = {text: baseline[text] for text in panel}
    model = evaluator.configuration(entries(current))
    options = []
    for edit in (*GRAMMATICAL, *lexical_edits(hypothesis_examples, model)):
        candidate = applicable(edit, current, evaluator)
        if candidate is not None:
            options.append((edit.family, edit.name, candidate))
    for index, edit in enumerate(current):
        options.append((edit.family, f"remove/{edit.name}", current[:index] + current[index + 1 :]))

    ranked = defaultdict(list)
    metrics = []
    for family, name, candidate in options:
        try:
            prediction = evaluator.predict(candidate, list(panel))
        except IncompatibleRevision:
            continue
        fixed = [text for text in panel if prediction[text] == panel[text] != base[text]]
        broken = [text for text in panel if prediction[text] != panel[text] == base[text]]
        gain = sum(len(text.encode()) for text in fixed) - sum(
            len(text.encode()) for text in broken
        )
        metrics.append({"family": family, "name": name, "fixed": len(fixed), "broken": len(broken)})
        signature = gain, len(fixed) - len(broken), len(fixed), -len(entries(candidate))
        ranked[family].append((signature, candidate))
    selected = {}
    joins = []
    for family in FAMILIES:
        if not ranked[family]:
            continue
        ordered = sorted(ranked[family], key=lambda row: row[0], reverse=True)
        best = ordered[0][1]
        selected[family] = best
        if len(best) == len(current) + 1:
            joins.append(best[-1])
        alternate = next(
            (state for signature, state in ordered[1:] if signature[2] >= 2 and state != best),
            None,
        )
        if alternate is not None:
            selected[f"{family}_alternate"] = alternate
    if len(joins) > 1:
        combined = current
        for edit in joins:
            combined = applicable(edit, combined, evaluator) or combined
        if len(combined) > len(current) + 1:
            selected["combined"] = combined
    return selected, {
        "previous_prediction_errors": [[text, expected] for text, expected in historical_errors],
        "structural_errors_on_previous_batch": [[text, expected] for text, expected in raw_misses],
        "historical_structural_errors_sampled": len(past_errors),
        "screening_texts": len(panel),
        "screening": metrics,
    }


def fit(
    evaluator: Evaluator,
    current: Program,
    counts: Counts,
    feedback: list[Row],
    cycle: int,
    direction: dict | None = None,
) -> tuple[dict[str, bytes], dict]:
    baseline = evaluator.predict(current, list(counts))
    model, control_flips, literal = fit_candidate(current, baseline, counts)
    verify(model, counts, baseline, control_flips)
    bundles = {"literal": model}
    candidates = {"literal": literal}
    tested, analysis = propose(evaluator, current, counts, feedback, cycle, baseline)
    if cycle >= FIRST_RESOURCE_CYCLE:
        retained = programs(current, entries(current), cycle)
        tested.update(retained)
        analysis["resource_candidates"] = list(retained)
    if direction is not None:
        new_edit = edit_for(direction)
        patched = current
        if any(op[0] == "patterns_subset" for op in new_edit.operations):
            patched = tuple(
                item
                for item in current
                if not any(op[0] == "patterns_subset" for op in item.operations)
            )
        tested["new_direction"] = (*patched, new_edit)
        reset = tuple(edit for edit in current if edit.family == "resources")
        if reset != current:
            tested["simplify_to_resources"] = reset
        analysis["new_direction"] = direction
    for family, program in tested.items():
        try:
            raw = evaluator.predict(program, list(counts))
        except IncompatibleRevision:
            if family == "new_direction":
                raise
            analysis.setdefault("incompatible_revisions", []).append(family)
            continue
        archive, corrected, result = fit_candidate(program, raw, counts)
        verify(archive, counts, raw, corrected)
        result["family"] = (
            "resources" if family.startswith("resources_") else family.removesuffix("_alternate")
        )
        if family == "new_direction" and direction is not None:
            result["family"] = direction["family"]
            result["hypothesis"] = direction["name"]
        result["removed_literal_keys"] = len(control_flips - corrected)
        result["introduced_literal_keys"] = len(corrected - control_flips)
        result["removed_keys"] = sorted(control_flips - corrected)
        result["introduced_keys"] = sorted(corrected - control_flips)
        candidates[family] = result
        bundles[family] = archive
    best = min(candidates, key=lambda name: candidates[name]["training_mdl_bytes"])
    best_revision = min(
        (name for name in candidates if name != "literal"),
        key=lambda name: candidates[name]["training_mdl_bytes"],
    )
    return bundles, {
        "choice": best,
        "best_revision": best_revision,
        "analysis": analysis,
        "candidates": candidates,
        "models": {
            "adopted": candidates[best],
            "revision": candidates[best_revision],
            "literal": literal,
        },
    }
