import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from random import Random
from zipfile import ZipFile

from llm_linguistics import codex
from llm_linguistics.collection import load_responses, pending, prepare, record
from llm_linguistics.data import Item, Request, Run, read_json, write_json
from llm_linguistics.mdl import predict

from ..evaluation.archive import PACKAGE, digest, pack_model, replace_member
from ..evaluation.compare import REFERENCE_PACKAGE, disable, reference_archive, structural
from ..evaluation.lexical_repertoire import decoded_categories
from ..evaluation.lexicon_encoding import encode_indexed_words, indexed_words
from ..model.constructions import Construction
from ..model.english_lexicon import inflection_stems
from ..model.text import is_japanese, japanese_analysis_text, tokens_for
from .observations import through_exp16

OBSERVATIONS = Path(__file__).resolve().parents[1] / "observations"
VARIETIES = {"en": "standard contemporary English", "ja": "現代標準日本語"}
SEED = 1801


def english_stems(text: str) -> set[str]:
    return {stem for token in tokens_for(text) for stem in inflection_stems(token.lower())}


def withdraw_stems(archive: bytes, package: str, stems: dict[str, set[str]]) -> bytes:
    member = f"{package}/en.bin"
    with ZipFile(BytesIO(archive)) as files:
        raw, metadata = indexed_words(files.read(member))
        for name in files.namelist():
            if not name.endswith(".py"):
                continue
            source = files.read(name).decode()
            if any(stem in source for stem in stems["ja"]) or any(
                stems["en"].intersection(inflection_stems(word))
                for word in re.findall(r"[a-z]+", source.lower())
            ):
                raise ValueError(f"A withheld stem is listed in {name}.")
    retained = {
        word: mask
        for word, mask in raw.items()
        if not stems["en"].intersection(inflection_stems(word))
    }
    decoded = decoded_categories(retained, metadata)
    if any(stems["en"].intersection(inflection_stems(word)) for word in decoded):
        raise ValueError("The vocabulary still contains a withheld verb form.")
    return replace_member(archive, member, encode_indexed_words(retained, metadata))


def freeze(directory: Path) -> dict:
    pairs = read_json(OBSERVATIONS / "pairs.json")
    history = through_exp16()
    stems: dict[str, set[str]] = {language: set() for language in VARIETIES}
    seen = {japanese_analysis_text(text) if is_japanese(text) else text for text in history.counts}
    all_english = {
        stem for text in history.counts if not is_japanese(text) for stem in english_stems(text)
    }
    item_ids = list(range(1, 2 * len(pairs) + 1))
    Random(SEED).shuffle(item_ids)
    items: dict[str, list[Item]] = defaultdict(list)
    annotated = []
    for pair in pairs:
        language = pair["language"]
        group = []
        roots = set(pair["stems"])
        if language == "en" and roots & all_english:
            raise ValueError(f"Observed English stem in holdout: {roots & all_english}.")
        if language == "ja" and any(root in text for root in roots for text in seen):
            raise ValueError(f"Observed Japanese stem in holdout: {roots}.")
        stems[language].update(roots)
        for text in (pair["positive"], pair["negative"]):
            key = japanese_analysis_text(text) if language == "ja" else text
            if key in seen:
                raise ValueError(f"Repeated observation in probe: {text!r}.")
            seen.add(key)
            observed_roots = (
                english_stems(text) if language == "en" else {r for r in roots if r in text}
            )
            if roots - observed_roots:
                raise ValueError(f"Missing held-out stem in {text!r}.")
            item = Item(f"q{item_ids.pop():03}", text, pair["construction"])
            items[language].append(item)
            group.append(item.id)
        annotated.append(
            {
                "language": language,
                "construction": pair["construction"],
                "stems": sorted(roots),
                "ids": group,
            }
        )

    ref = withdraw_stems(
        structural(reference_archive(), REFERENCE_PACKAGE), REFERENCE_PACKAGE, stems
    )
    candidate = withdraw_stems(structural(pack_model(), PACKAGE), PACKAGE, stems)
    archives = {"exp17": ref, "exp18": candidate} | {
        f"exp18_without_{family}": disable(candidate, family) for family in Construction
    }
    all_items = [item for rows in items.values() for item in rows]
    examples = [("text", row.sentence) for row in all_items]
    models = {
        name: {
            "archive_sha256": digest(archive),
            "answers": dict(
                zip((item.id for item in all_items), predict(archive, examples), strict=True)
            ),
        }
        for name, archive in archives.items()
    }
    frozen = {"corpus_sha256": history.digest, "pairs": annotated, "models": models}
    for language, variety in VARIETIES.items():
        path = directory / language
        run = prepare(
            items[language], backend="codex", language=language, variety=variety, seed=SEED
        )
        if (path / "manifest.json").exists():
            if Run.load(path) != run:
                raise ValueError(f"The probe manifests changed at {path}.")
        else:
            run.save(path)
    fingerprint = directory / "predictions.json"
    if fingerprint.exists():
        if read_json(fingerprint) != frozen:
            raise ValueError("Probe forecasts changed after freezing.")
    else:
        write_json(fingerprint, frozen)
    return frozen


def collect(directory: Path, *, workers: int) -> None:
    read_json(directory / "predictions.json")
    runs = [(directory / language, Run.load(directory / language)) for language in VARIETIES]
    tasks = [(path, run, request) for path, run in runs for request in pending(path, run)]

    def observe(task: tuple[Path, Run, Request]) -> None:
        path, run, request = task
        source, raw = codex.query(request, run, timeout=90)
        record(path, run, request.id, raw, source_id=source, audit="codex_events")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(tasks), workers):
            list(pool.map(observe, tasks[start : start + workers]))


def score(directory: Path) -> dict:
    frozen = read_json(directory / "predictions.json")
    actual = {}
    sources = set()
    sentences = {}
    for language in VARIETIES:
        path = directory / language
        run = Run.load(path)
        sentences.update({item.id: item.sentence for item in run.items})
        for response in load_responses(path, run):
            if response.audit != "codex_events" or response.source_id in sources:
                raise ValueError(f"Invalid or reused response at {path}.")
            sources.add(response.source_id)
            actual.update(response.answers)

    reports = {}
    pairs = frozen["pairs"]
    for name, model in frozen["models"].items():
        expected = model["answers"]
        groups = defaultdict(list)
        for pair in pairs:
            labels = tuple(expected[item] for item in pair["ids"])
            observed = tuple(actual.get(item) for item in pair["ids"])
            groups[pair["language"], pair["construction"], bool(pair["stems"])].append(
                (labels, observed)
            )
        reports[name] = [
            {
                "language": language,
                "construction": construction,
                "held_out_stem": held,
                "pairs": len(rows),
                "intended_contrasts": sum(labels == (True, False) for labels, _ in rows),
                "observed_pairs": sum(None not in observed for _, observed in rows),
                "terra_intended_contrasts": sum(observed == (True, False) for _, observed in rows),
                "terra_pair_agreement": sum(labels == observed for labels, observed in rows),
                "terra_item_agreement": sum(
                    label == vote
                    for labels, observed in rows
                    for label, vote in zip(labels, observed, strict=True)
                ),
            }
            for (language, construction, held), rows in sorted(groups.items())
        ]
    return {"texts": len(sentences), "terra_judgments": len(actual), "models": reports}
