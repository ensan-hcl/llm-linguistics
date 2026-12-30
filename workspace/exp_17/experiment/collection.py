import subprocess
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from time import monotonic, sleep

from llm_linguistics import codex
from llm_linguistics.collection import pending, record
from llm_linguistics.data import Request, Run

REQUESTS_PER_WINDOW = 75
WINDOW_SECONDS = 62
RETRY_DELAYS = (3, 10, 30, 60)


class RequestPacer:
    def __init__(self) -> None:
        self.starts: deque[float] = deque()
        self.lock = Lock()

    def wait(self) -> None:
        while True:
            with self.lock:
                now = monotonic()
                while self.starts and now - self.starts[0] >= WINDOW_SECONDS:
                    self.starts.popleft()
                if len(self.starts) < REQUESTS_PER_WINDOW:
                    self.starts.append(now)
                    return
                delay = self.starts[0] + WINDOW_SECONDS - now
            sleep(delay)


def collect(directory: Path, runs: dict[str, Run], pacer: RequestPacer, workers: int) -> None:
    requests = [
        (directory / language, run, request)
        for language, run in runs.items()
        for request in pending(directory / language, run)
    ]

    def observe(task: tuple[Path, Run, Request]) -> None:
        path, run, request = task
        for attempt in range(len(RETRY_DELAYS) + 1):
            try:
                pacer.wait()
                source, raw = codex.query(request, run, timeout=90)
                record(path, run, request.id, raw, source_id=source, audit="codex_events")
            except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as error:
                print(f"{directory.name}/{run.language}/{request.id}: {error}", flush=True)
                if attempt == len(RETRY_DELAYS):
                    raise
                sleep(RETRY_DELAYS[attempt])
            else:
                return

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for start in range(0, len(requests), workers):
            list(executor.map(observe, requests[start : start + workers]))
