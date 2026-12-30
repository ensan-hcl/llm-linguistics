import argparse
import json
import subprocess
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Lock
from time import monotonic, sleep

from llm_linguistics import codex
from llm_linguistics.collection import DEFAULT_MODEL, load_responses, pending, prepare, record
from llm_linguistics.data import Item, Request, Run, read_json, write_json
from llm_linguistics.mdl import predict

from .fit import Counts, fit, patched_bundle, serialized
from .sampling import PER_LANGUAGE, SEED, SOURCE_HASHES, VARIETIES, key, pool, sample

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
CYCLES = 50
REQUEST_WINDOW_SECONDS = 62
REQUESTS_PER_WINDOW = 75


class RequestPacer:
    def __init__(self) -> None:
        self.starts: deque[float] = deque()
        self.lock = Lock()

    def wait_for_slot(self) -> None:
        while True:
            with self.lock:
                now = monotonic()
                while self.starts and now - self.starts[0] >= REQUEST_WINDOW_SECONDS:
                    self.starts.popleft()
                if len(self.starts) < REQUESTS_PER_WINDOW:
                    self.starts.append(now)
                    return
                delay = self.starts[0] + REQUEST_WINDOW_SECONDS - now
            sleep(delay)


def import_run(directory: Path, counts: Counts, sources: set[str], *, current: bool) -> None:
    run = Run.load(directory)
    responses = load_responses(directory, run)
    if len(responses) != len(run.requests):
        raise ValueError(f"Incomplete judgments at {directory}.")
    if current and (run.model, run.effort, run.backend, run.repeats, run.batch_size) != (
        DEFAULT_MODEL,
        "low",
        "codex",
        1,
        1,
    ):
        raise ValueError(f"Unexpected observation settings at {directory}.")
    texts = {item.id: item.sentence for item in run.items}
    for response in responses:
        if current and (response.audit != "codex_events" or response.source_id in sources):
            raise ValueError(f"Expected a fresh audited session at {directory}.")
        sources.add(response.source_id)
        for identifier, answer in response.answers.items():
            counts.setdefault(texts[identifier], Counter())[answer] += 1


def initial_counts() -> tuple[Counts, set[str]]:
    counts: Counts = {}
    sources: set[str] = set()
    for n in range(1, 10):
        for manifest in sorted((WORKSPACE / f"exp_{n}").rglob("manifest.json")):
            import_run(manifest.parent, counts, sources, current=False)
    if (len(counts), sum(votes.total() for votes in counts.values())) != (5247, 6199):
        raise ValueError("The original observation corpus has changed.")
    gate = WORKSPACE / "benchmarks" / "diagnostic_gate" / "runs"
    for manifest in sorted(gate.rglob("manifest.json")):
        import_run(manifest.parent, counts, sources, current=False)
    if len(counts) <= 5247:
        raise ValueError("Diagnostic observations are missing.")
    return counts, sources


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def training_digest(counts: Counts) -> str:
    return digest(serialized([(text, votes[False], votes[True]) for text, votes in counts.items()]))


def freeze(out: Path, round_dir: Path, counts: Counts) -> dict:
    path = round_dir / "frozen.json"
    training = training_digest(counts)
    if path.exists():
        previous = read_json(path)
        if previous["training_sha256"] != training:
            raise ValueError(f"The training data changed for {round_dir}.")
        return previous
    bundles, scores = fit(counts)
    for name, model in bundles.items():
        checksum = digest(model)
        model_path = out / "models" / f"{checksum}.zip"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        if not model_path.exists():
            model_path.write_bytes(model)
        scores[name]["archive_sha256"] = checksum
    result = {
        "training_texts": len(counts),
        "training_judgments": sum(votes.total() for votes in counts.values()),
        "training_sha256": training,
        "models": scores,
    }
    write_json(path, result)
    return result


def load_archive(out: Path, details: dict) -> bytes:
    checksum = details["archive_sha256"]
    archive = (out / "models" / f"{checksum}.zip").read_bytes()
    if digest(archive) != checksum:
        raise ValueError("Frozen model archive changed.")
    return archive


def create_runs(
    round_dir: Path, n: int, counts: Counts, pools: dict[str, dict[str, tuple[str, str]]]
) -> dict[str, Run]:
    seen = {key(text) for text in counts}
    runs = {}
    for language, variety in VARIETIES.items():
        directory = round_dir / language
        items = sample(pools[language], seen, n, language)
        if (directory / "manifest.json").exists():
            run = Run.load(directory)
            if run.items != items:
                raise ValueError(f"The sampled items changed for {directory}.")
        else:
            run = prepare(items, backend="codex", language=language, variety=variety, seed=SEED + n)
            run.save(directory)
        seen.update(key(item.sentence) for item in items)
        runs[language] = run
    return runs


def freeze_predictions(
    out: Path, round_dir: Path, frozen: dict, items: list[Item]
) -> dict[str, list[bool]]:
    path = round_dir / "predictions.json"
    examples = [("text", item.sentence) for item in items]
    computed = {
        name: predict(load_archive(out, details), examples)
        for name, details in frozen["models"].items()
    }
    if path.exists():
        if read_json(path) != computed:
            raise ValueError(f"Frozen predictions changed at {round_dir}.")
    else:
        write_json(path, computed)
    return computed


def collect(round_dir: Path, runs: dict[str, Run], workers: int, pacer: RequestPacer) -> None:
    requests = [
        (round_dir / language, run, request)
        for language, run in runs.items()
        for request in pending(round_dir / language, run)
    ]

    def observe(task: tuple[Path, Run, Request]) -> None:
        directory, run, request = task
        waits = (3, 10, 30, 60)
        for attempt in range(len(waits) + 1):
            try:
                pacer.wait_for_slot()
                source, raw = codex.query(request, run, timeout=90)
                record(directory, run, request.id, raw, source_id=source, audit="codex_events")
            except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as error:
                print(f"{round_dir.name}/{run.language}/{request.id}: {error}", flush=True)
                if attempt == len(waits):
                    raise
                sleep(waits[attempt])
            else:
                return

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for start in range(0, len(requests), workers):
            list(executor.map(observe, requests[start : start + workers]))


def settle(
    out: Path,
    round_dir: Path,
    frozen: dict,
    counts: Counts,
    sources: set[str],
    runs: dict[str, Run],
    predictions: dict[str, list[bool]],
) -> dict:
    batch: Counts = {}
    for language in runs:
        import_run(round_dir / language, batch, sources, current=True)
    items = [item for run in runs.values() for item in run.items]
    texts = [item.sentence for item in items]
    if len(batch) != PER_LANGUAGE * len(VARIETIES) or counts.keys() & batch.keys():
        raise ValueError("Expected a completely new batch of 100 texts.")
    labels = [next(iter(batch[text])) for text in texts]
    if any(votes.total() != 1 for votes in batch.values()):
        raise ValueError("Expected exactly one judgment for each new text.")
    results = {}
    for name, details in frozen["models"].items():
        model = load_archive(out, details)
        raw = predictions[name]
        exceptions = [
            text
            for text, predicted, observed in zip(texts, raw, labels, strict=True)
            if predicted != observed
        ]
        repaired = patched_bundle(model, exceptions)
        if predict(repaired, [("text", text) for text in texts]) != labels:
            raise ValueError("The test repair differs from the judgments.")
        additional_bytes = len(repaired) - len(model)
        results[name] = {
            "correct": len(texts) - len(exceptions),
            "test_repair_bytes": additional_bytes,
            "mdl_bytes": round(details["training_mdl_bytes"] + additional_bytes, 6),
            "patched_sha256": digest(repaired),
        }
    report = {"test_texts": len(texts), "models": results}
    path = round_dir / "score.json"
    if path.exists():
        if read_json(path) != report:
            raise ValueError(f"The recorded score changed for {round_dir}.")
    else:
        write_json(path, report)
    counts.update(batch)
    return report


def summarize(out: Path, reports: list[dict], counts: Counts) -> None:
    scores = {}
    for name in reports[-1]["models"]:
        rows = [report["models"][name] for report in reports]
        total_test_bytes = sum(row["test_repair_bytes"] for row in rows)
        scores[name] = {
            "correct": sum(row["correct"] for row in rows),
            "cumulative_test_repair_bytes": total_test_bytes,
            "mean_round_mdl_bytes": round(sum(row["mdl_bytes"] for row in rows) / len(rows), 6),
            "first_round": rows[0],
            "last_round": rows[-1],
        }
    final = {
        "completed_cycles": len(reports),
        "new_judgments": sum(report["test_texts"] for report in reports),
        "training_texts_after_last_cycle": len(counts),
        "training_judgments_after_last_cycle": sum(votes.total() for votes in counts.values()),
        "models": scores,
    }
    path = out / "results.json"
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    draft.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the exp15 sequential MDL comparison.")
    parser.add_argument("blimp", type=Path)
    parser.add_argument("jcola", type=Path)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    out = args.output.resolve()
    counts, sources = initial_counts()
    pools = {"en": pool("en", args.blimp), "ja": pool("ja", args.jcola)}
    protocol = out / "protocol.json"
    settings = {
        "cycles": CYCLES,
        "batch_per_language": PER_LANGUAGE,
        "model": DEFAULT_MODEL,
        "effort": "low",
        "backend": "codex",
        "batch_size": 1,
        "seed": SEED,
        "source_sha256": SOURCE_HASHES,
        "initial_training_sha256": training_digest(counts),
        "initial_training_texts": len(counts),
        "initial_training_judgments": sum(votes.total() for votes in counts.values()),
    }
    if protocol.exists():
        if read_json(protocol) != settings:
            raise ValueError("Protocol drift in an existing run.")
    else:
        write_json(protocol, settings)

    reports = []
    pacer = RequestPacer()
    for n in range(1, CYCLES + 1):
        start = out / "rounds" / f"{n:02}"
        frozen = freeze(out, start, counts)
        runs = create_runs(start, n, counts, pools)
        items = [item for run in runs.values() for item in run.items]
        predictions = freeze_predictions(out, start, frozen, items)
        if not (start / "score.json").is_file():
            print(f"Cycle {n:02}: {len(items)} frozen predictions per model", flush=True)
            if args.prepare_only:
                return
            collect(start, runs, args.workers, pacer)
        report = settle(out, start, frozen, counts, sources, runs, predictions)
        reports.append(report)
        summarize(out, reports, counts)
        formatted = ", ".join(
            f"{name} {row['correct']}/100, {row['mdl_bytes']:.0f} B"
            for name, row in report["models"].items()
        )
        print(f"Cycle {n:02} complete: {formatted}", flush=True)

    final = freeze(out, out / "final", counts)
    print(f"Final training fit: {final['training_texts']} texts", flush=True)


if __name__ == "__main__":
    main()
