from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from llm_linguistics import codex
from llm_linguistics.collection import load_responses, pending, prepare, record
from llm_linguistics.data import Item, Request, Run, read_json, write_json
from llm_linguistics.mdl import predict

from ..evaluation.archive import PACKAGE, digest, pack_model
from ..evaluation.compare import REFERENCE_PACKAGE, reference_archive, select_mode, structural
from ..model import Grammar
from ..model.signals import language_of, surface_units
from .observations import through_exp16

OBSERVATIONS = Path(__file__).resolve().parents[1] / "observations"
VARIETIES = {"en": "standard contemporary English", "ja": "現代標準日本語"}
SEED = 1901


def freeze(directory: Path) -> dict:
    history = through_exp16()
    seen = {(language_of(text), surface_units(text, language_of(text))) for text in history.counts}
    pairs = read_json(OBSERVATIONS / "pairs.json")
    ids = list(range(1, 2 * len(pairs) + 1))
    Random(SEED).shuffle(ids)
    items: dict[str, list[Item]] = defaultdict(list)
    by_pair = []
    for pair in pairs:
        language, condition = pair["language"], pair["condition"]
        group = []
        for text in pair["texts"]:
            key = language, surface_units(text, language)
            if key in seen:
                raise ValueError(f"The probe duplicates an observed or planned text: {text!r}.")
            seen.add(key)
            item = Item(f"q{ids.pop():03}", text, condition)
            items[language].append(item)
            group.append(item.id)
        by_pair.append({"language": language, "condition": condition, "ids": group})

    candidate = structural(pack_model(), PACKAGE)
    archives = {
        "exp17": structural(reference_archive(), REFERENCE_PACKAGE),
        "exp19": candidate,
        "strength_without_competition": select_mode(candidate, "absolute"),
        "pure_stability": select_mode(candidate, "stability"),
    }
    flat = [item for rows in items.values() for item in rows]
    examples = [("text", row.sentence) for row in flat]
    predictions = {
        name: {
            "sha256": digest(archive),
            "answers": dict(
                zip((item.id for item in flat), predict(archive, examples), strict=True)
            ),
        }
        for name, archive in archives.items()
    }
    grammar = Grammar()
    traces = {}
    for item in flat:
        detail = grammar.inspect(item.sentence)
        detail["units"] = list(detail["units"])
        traces[item.id] = {
            name: detail[name]
            for name in ("units", "support", "best_edit", "pressure", "score", "threshold")
        }
    frozen = {
        "corpus_sha256": history.digest,
        "pairs": by_pair,
        "models": predictions,
        "traces": traces,
    }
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
    path = directory / "predictions.json"
    if path.exists():
        if read_json(path) != frozen:
            raise ValueError("Probe forecasts changed after freezing.")
    else:
        write_json(path, frozen)
    return frozen


def collect(directory: Path, workers: int) -> None:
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
    used = through_exp16().sessions
    actual: dict[str, bool] = {}
    sentences: dict[str, str] = {}
    for language in VARIETIES:
        path = directory / language
        run = Run.load(path)
        sentences.update({item.id: item.sentence for item in run.items})
        for response in load_responses(path, run):
            if response.audit != "codex_events" or response.source_id in used:
                raise ValueError("The probe used an unaudited or reused session.")
            used.add(response.source_id)
            actual.update(response.answers)
    evaluations = {}
    for name, model in frozen["models"].items():
        predictions = model["answers"]
        scores = {}
        for language in VARIETIES:
            groups = [row["ids"] for row in frozen["pairs"] if row["language"] == language]
            complete = [group for group in groups if all(item in actual for item in group)]
            scored = [item for group in groups for item in group if item in actual]
            scores[language] = {
                "correct_texts": sum(predictions[item] == actual[item] for item in scored),
                "texts": len(scored),
                "correct_pairs": sum(
                    all(predictions[i] == actual[i] for i in group) for group in complete
                ),
                "pairs": len(complete),
            }
        evaluations[name] = scores
    return {"judgments": len(actual), "texts": len(sentences), "models": evaluations}
