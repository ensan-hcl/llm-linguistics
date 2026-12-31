from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from subprocess import TimeoutExpired
from threading import Lock
from time import monotonic, sleep

from llm_linguistics import codex
from llm_linguistics.collection import load_responses, pending, record
from llm_linguistics.data import Request, Run, read_json

from .sampling import PER_LANGUAGE, VARIETY


class Pacer:
    def __init__(self, interval: float) -> None:
        self.interval = interval
        self.next_slot = 0.0
        self.lock = Lock()

    def wait(self) -> None:
        with self.lock:
            now = monotonic()
            target = max(now, self.next_slot)
            self.next_slot = target + self.interval
        sleep(max(0.0, target - now))


def collect(directory: Path, *, workers: int, interval: float, limit: int | None = None) -> None:
    if not (directory / "predictions.json").is_file():
        raise ValueError("Predictions must be frozen before observation.")
    jobs = []
    for lang in VARIETY:
        path = directory / lang
        run = Run.load(path)
        jobs.extend((path, run, request) for request in pending(path, run))
    pacer = Pacer(interval)

    def observe(path: Path, run: Run, request: Request) -> None:
        waits = (3, 10, 30, 60)
        for attempt in range(len(waits) + 1):
            try:
                pacer.wait()
                source, raw = codex.query(
                    request,
                    run,
                    timeout=100,
                    allow_startup_reconnect=True,
                )
                record(path, run, request.id, raw, source_id=source, audit="codex_events")
            except (RuntimeError, TimeoutExpired, ValueError, OSError) as error:
                print(f"{path.name}/{request.id}: {error}", flush=True)
                if attempt == len(waits):
                    raise
                sleep(waits[attempt])
            else:
                return

    picked = jobs[:limit]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(observe, path, run, request) for path, run, request in picked]
        try:
            for count, future in enumerate(as_completed(futures), 1):
                future.result()
                if count % 25 == 0 or count == len(picked):
                    print(
                        f"{directory.name} new audited responses {count}/{len(picked)}", flush=True
                    )
        except (Exception, KeyboardInterrupt):
            for future in futures:
                future.cancel()
            raise


def batch(directory: Path, session_ids: set[str]) -> list[tuple[str, str, str, str, bool]]:
    before = read_json(directory / "predictions.json")
    rows = []
    for language in VARIETY:
        path = directory / language
        run = Run.load(path)
        responses = load_responses(path, run)
        if len(responses) != PER_LANGUAGE:
            raise ValueError(f"Expected {PER_LANGUAGE} audited responses in {path}.")
        answers = {}
        for response in responses:
            if response.source_id in session_ids or response.audit != "codex_events":
                raise ValueError(f"Invalid singleton provenance in {path}.")
            session_ids.add(response.source_id)
            answers.update(response.answers)
        for item in run.items:
            if item.id not in before["predictions"]:
                raise ValueError(f"Missing frozen prediction for {item.id}.")
            rows.append((language, item.id, item.sentence, item.condition, answers[item.id]))
    return rows
