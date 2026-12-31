import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from threading import Lock
from time import monotonic, sleep
from typing import TypedDict

from llm_linguistics import codex
from llm_linguistics.collection import DEFAULT_MODEL, load_responses, pending, prepare, record
from llm_linguistics.data import Item, Request, Run, read_json, write_json
from llm_linguistics.mdl import pack_theory, predict

from .grammar import DEFAULT, GROUPS, structural
from .sampling import freeze_batch
from .specialize import specialize

HERE = Path(__file__).resolve().parent
MODEL_FILES = ("__init__.py", "grammar.py", "lexicon.py")
LANGUAGE = "zh"
VARIETY = "contemporary Standard Mandarin Chinese (Putonghua, written in simplified Chinese)"
SEED = 220_000
CYCLES = 50
ITEMS = 100
SAMPLER_SHA = sha256((HERE / "sampling.py").read_bytes()).hexdigest()
SOURCE_SHA = sha256(b"".join((HERE / name).read_bytes() for name in MODEL_FILES)).hexdigest()


class Cost(TypedDict):
    features: list[str]
    archive_bytes: int
    structure_bytes: int
    repair_bytes_increment: int
    repairs: int
    feature_additions: list[str]
    feature_removals: list[str]


def package(features: tuple[str, ...], repairs: list[str]) -> bytes:
    grammar = specialize((HERE / "grammar.py").read_text(encoding="utf-8"), features)
    with TemporaryDirectory(prefix="exp22-fit-", dir="/tmp") as temp:
        root = Path(temp)
        model = root / "exp22_model"
        model.mkdir()
        for name in MODEL_FILES:
            source = grammar.encode() if name == "grammar.py" else (HERE / name).read_bytes()
            (model / name).write_bytes(source)
        (model / "fit.json").write_text(
            json.dumps(
                {"features": features, "repairs": sorted(repairs)},
                ensure_ascii=False,
                separators=(",", ":"),
            ),
            encoding="utf-8",
        )
        return pack_theory(
            root,
            [f"exp22_model/{file.name}" for file in model.iterdir()],
            {LANGUAGE: ("exp22_model.grammar", "Grammar")},
        )


def archive_model(path: Path, archive: bytes) -> str:
    checksum = sha256(archive).hexdigest()
    if path.exists() and path.read_bytes() != archive:
        raise ValueError(f"Model archive changed at {path}.")
    if not path.exists():
        path.write_bytes(archive)
    return checksum


def freeze(directory: Path, number: int, previous: dict, history: dict) -> Run:
    path = directory / "manifest.json"
    features = tuple(previous["adopted"])
    if path.exists():
        run = Run.load(directory)
    else:
        newest = previous.get("errors_by_family", {})
        items = freeze_batch(
            number,
            set(history),
            features,
            {family: Counter(newest.get(family, {})) for family in GROUPS},
        )
        run = prepare(
            items,
            model=DEFAULT_MODEL,
            backend="codex",
            language=LANGUAGE,
            variety=VARIETY,
            seed=SEED + number,
        )
    if len(run.items) != ITEMS or (
        run.model,
        run.effort,
        run.batch_size,
        run.repeats,
        run.backend,
    ) != (DEFAULT_MODEL, "low", 1, 1, "codex"):
        raise ValueError("The manifest must specify 100 single-text Terra sessions.")
    frozen_archive = directory / "before.zip"
    archive = frozen_archive.read_bytes() if frozen_archive.exists() else package(features, [])
    if not path.exists():
        directory.mkdir(parents=True, exist_ok=True)
    checksum = archive_model(directory / "before.zip", archive)
    predictions = dict(
        zip(
            [item.id for item in run.items],
            predict(archive, [(LANGUAGE, item.sentence) for item in run.items]),
            strict=True,
        )
    )
    frozen = {"archive_sha256": checksum, "features": list(features), "predictions": predictions}
    prediction_file = directory / "predictions.json"
    if prediction_file.exists():
        saved = read_json(prediction_file)
        if any(saved.get(key) != value for key, value in frozen.items()):
            raise ValueError(f"Prediction drift in {directory}.")
    else:
        write_json(
            prediction_file,
            {**frozen, "sampler_sha256": SAMPLER_SHA, "model_source_sha256": SOURCE_SHA},
        )
    if not path.exists():
        run.save(directory)
    return run


class Pacer:
    def __init__(self, interval: float) -> None:
        self.interval = interval
        self.next = 0.0
        self.lock = Lock()

    def wait(self) -> None:
        with self.lock:
            now = monotonic()
            target = max(now, self.next)
            self.next = target + self.interval
        sleep(max(0.0, target - now))


def collect(directory: Path, run: Run, workers: int, pacer: Pacer, limit: int | None) -> None:
    requests = pending(directory, run)[:limit]

    def observe(request: Request) -> None:
        waits = (3, 10, 30, 60)
        for attempt in range(len(waits) + 1):
            try:
                pacer.wait()
                source, raw = codex.query(request, run, timeout=100)
                record(directory, run, request.id, raw, source_id=source, audit="codex_events")
            except (RuntimeError, TimeoutExpired, ValueError, OSError) as error:
                print(f"{directory.name}/{request.id}: {error}", flush=True)
                if attempt == len(waits):
                    raise
                sleep(waits[attempt])
            else:
                return

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for start in range(0, len(requests), workers):
            list(executor.map(observe, requests[start : start + workers]))
            print(
                f"{directory.name} live responses {ITEMS - len(pending(directory, run))}/{ITEMS}",
                flush=True,
            )


def batch_observations(directory: Path, run: Run, sources: set[str]) -> list[tuple[Item, bool]]:
    responses = load_responses(directory, run)
    if len(responses) != ITEMS:
        raise ValueError(f"Need {ITEMS} audited judgments in {directory}.")
    answers = {}
    for response in responses:
        if response.source_id in sources or response.audit != "codex_events":
            raise ValueError("Reused source session or missing audit.")
        sources.add(response.source_id)
        answers.update(response.answers)
    if len(answers) != ITEMS:
        raise ValueError(f"Missing single-text judgments in {directory}.")
    return [(item, answers[item.id]) for item in run.items]


def summarize_errors(batch: list[tuple[Item, bool]], predictions: dict):
    errors: dict[str, Counter] = {family: Counter() for family in GROUPS}
    examples = {"overaccept": [], "underaccept": []}
    for item, answer in batch:
        outcome = predictions[item.id]
        if outcome != answer:
            error = "overaccept" if outcome else "underaccept"
            errors[item.condition.split("/")[0]][error] += 1
            if len(examples[error]) < 12:
                examples[error].append({"text": item.sentence, "condition": item.condition})
    return errors, examples


def candidate_features(
    current: tuple[str, ...], errors: dict[str, Counter], number: int
) -> list[tuple[str, ...]]:
    high_error = sorted(GROUPS, key=lambda family: sum(errors[family].values()), reverse=True)
    rotating = tuple(GROUPS)[(number - 1) % len(GROUPS)]
    options = list(
        dict.fromkeys(
            feature for family in (*high_error[:3], rotating) for feature in GROUPS[family]
        )
    )
    changes: list[tuple[str, ...]] = [(feature,) for feature in options]
    # Check whether already-adopted special cases can be removed, singly or together.
    changes += [(feature,) for feature in current if feature not in options]
    changes += list(combinations(current, 2))[:8]
    # Explore small joint changes in the most error-prone construction family.
    changes += list(combinations(GROUPS[high_error[0]], 2))
    return list(
        dict.fromkeys(
            [current, *[tuple(sorted(set(current) ^ set(toggles))) for toggles in changes]]
        )
    )


def settle(
    directory: Path, run: Run, batch: list[tuple[Item, bool]], history: dict, number: int
) -> dict:
    frozen = read_json(directory / "predictions.json")
    current = tuple(frozen["features"])
    errors, examples = summarize_errors(batch, frozen["predictions"])
    before_archive = (directory / "before.zip").read_bytes()
    if predict(before_archive, [(LANGUAGE, text) for text in history]) != [
        structural(current, text) for text in history
    ]:
        raise ValueError("A new hypothesis changed the incumbent outside its selected rules.")
    before = {text for text, answer in history.items() if structural(current, text) != answer}
    candidates = candidate_features(current, errors, number)
    shortlist: list[Cost] = []
    for candidate in candidates:
        repairs = [
            text for text, answer in history.items() if structural(candidate, text) != answer
        ]
        archive = package(candidate, repairs)
        structure_bytes = len(package(candidate, []))
        shortlist.append(
            {
                "features": list(candidate),
                "archive_bytes": len(archive),
                "structure_bytes": structure_bytes,
                "repair_bytes_increment": len(archive) - structure_bytes,
                "repairs": len(repairs),
                "feature_additions": sorted(set(candidate) - set(current)),
                "feature_removals": sorted(set(current) - set(candidate)),
            }
        )
    winner = min(
        shortlist, key=lambda row: (row["archive_bytes"], len(row["features"]), row["features"])
    )
    chosen = tuple(winner["features"])
    remaining = [text for text, answer in history.items() if structural(chosen, text) != answer]
    archive = package(chosen, remaining)
    checksum = archive_model(directory / "after.zip", archive)
    if predict(archive, [(LANGUAGE, text) for text in history]) != list(history.values()):
        raise ValueError("The archive failed to reproduce the observed judgments.")
    report = {
        "cycle": number,
        "cumulative_texts": len(history),
        "new_judgments": len(run.items),
        "prefit_correct": ITEMS - sum(sum(count.values()) for count in errors.values()),
        "errors_by_family": errors,
        "error_examples": examples,
        "before": shortlist[0],
        "adopted": winner["features"],
        "after": winner,
        "removed_repairs": len(before - set(remaining)),
        "added_repairs": len(set(remaining) - before),
        "archive_sha256": checksum,
        "model_source_sha256": SOURCE_SHA,
        "candidates": shortlist,
    }
    write_json(directory / "score.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the independent Mandarin grammar cycles.")
    parser.add_argument("--cycles", type=int, default=CYCLES)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--interval", type=float, default=0.95)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if not (1 <= args.cycles <= CYCLES and args.workers > 0 and args.interval >= 0):
        parser.error("Use 1–50 cycles, positive workers and a nonnegative pacing interval.")
    if args.limit is not None and args.limit < 1:
        parser.error("The collection limit must be positive.")
    output = args.output
    settings = {
        "cycles": CYCLES,
        "items_per_cycle": ITEMS,
        "model": DEFAULT_MODEL,
        "source_sha256": SOURCE_SHA,
        "language": LANGUAGE,
        "variety": VARIETY,
        "backend": "codex",
        "effort": "low",
        "batch_size": 1,
        "seed": SEED,
    }
    protocol = output / "protocol.json"
    if not protocol.exists():
        write_json(protocol, settings)
    else:
        saved = read_json(protocol)
        saved.pop("source_sha256")
        if saved != {key: value for key, value in settings.items() if key != "source_sha256"}:
            raise ValueError("Protocol drift.")
    reports = []
    previous = {"adopted": sorted(DEFAULT)}
    history: dict[str, bool] = {}
    sources: set[str] = set()
    pacer = Pacer(args.interval)
    for number in range(1, args.cycles + 1):
        directory = output / "rounds" / f"{number:02}"
        score = directory / "score.json"
        if score.exists():
            run = Run.load(directory)
        else:
            run = freeze(directory, number, previous, history)
            if args.prepare_only:
                print(f"Cycle {number:02}: {ITEMS} predictions frozen.", flush=True)
                break
            collect(directory, run, args.workers, pacer, args.limit)
            if pending(directory, run):
                break
        batch = batch_observations(directory, run, sources)
        if (
            any(item.sentence in history for item, _ in batch)
            or len({item.sentence for item, _ in batch}) != ITEMS
        ):
            raise ValueError("A sentence was reused.")
        history.update((item.sentence, answer) for item, answer in batch)
        previous = (
            read_json(score) if score.exists() else settle(directory, run, batch, history, number)
        )
        postfit = previous["after"]
        reports.append(
            {
                key: value
                for key, value in previous.items()
                if key not in {"candidates", "error_examples"}
            }
        )
        results = output / "results.json"
        partial = results.with_suffix(".tmp")
        partial.write_text(
            json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        partial.replace(results)
        print(
            f"Cycle {number:02} complete: {previous['prefit_correct']}/{ITEMS}, "
            f"{postfit['repairs']} repairs, {postfit['archive_bytes']} B",
            flush=True,
        )
        if args.limit:
            break


if __name__ == "__main__":
    main()
