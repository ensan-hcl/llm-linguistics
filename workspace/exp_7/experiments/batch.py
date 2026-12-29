import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llm_linguistics.codex import query
from llm_linguistics.collection import pending, record
from llm_linguistics.data import Request, Run, read_json, write_json

from ..cycle import HERE, REPO, freeze, git, score
from ..grammar import Grammar
from .optimize import optimize

ROOT = HERE / "rounds"


def load_panels() -> dict[int, tuple[str, list[dict]]]:
    panels: dict[int, tuple[str, list[dict]]] = {}
    pairs: list[dict] = []
    for path in sorted(Path(__file__).with_name("panels").glob("*.txt")):
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            if " | " not in line:
                number, feature = line.split()
                if int(number) in panels:
                    raise ValueError(f"Duplicate panel {number}")
                pairs = []
                panels[int(number)] = (feature, pairs)
            else:
                name, first, second = line.split(" | ", maxsplit=2)
                pairs.append({"name": name, "condition": feature, "sentences": [first, second]})
    return panels


def commit(message: str, *paths: Path) -> None:
    relative = [str(path.relative_to(REPO)) for path in paths]
    if not git("status", "--porcelain", "--", *relative):
        return
    git("add", "--", *relative)
    subprocess.run(
        ["git", "commit", "-m", message, "--", *relative],
        check=True,
        cwd=REPO,
        stdout=subprocess.DEVNULL,
    )


def observe(directory: Path, run: Run, workers: int) -> None:
    def one(request: Request) -> None:
        failed = None
        for _ in range(3):
            try:
                source, raw = query(request, run, timeout=90)
                record(directory, run, request.id, raw, source_id=source, audit="codex_events")
                return
            except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
                failed = error
        raise RuntimeError(f"No audited response for {directory.name}/{request.id}") from failed

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, pending(directory, run)))


def run_round(number: int, feature: str, pairs: list[dict], workers: int) -> None:
    name = f"round_{number:03}"
    directory = ROOT / name
    cases, hypothesis = directory / "cases.json", directory / "hypothesis.json"
    report, decision = directory / "score.json", directory / "decision.json"
    proposal = {"candidate": feature}
    if not cases.exists():
        write_json(cases, pairs)
    if not hypothesis.exists():
        write_json(hypothesis, proposal)
    if read_json(cases) != pairs or read_json(hypothesis) != proposal:
        raise ValueError(f"Saved hypothesis differs for {name}")
    if decision.exists() and report.exists():
        commit(f"test(exp7): score {name} {feature}", directory)
        return

    commit(f"test(exp7): register {name} {feature}", cases, hypothesis)
    manifest, frozen = directory / "manifest.json", directory / "freeze.json"
    if not manifest.exists():
        freeze(directory, 70300 + number, len(pairs), 1, "codex")
    commit(f"test(exp7): freeze {name} before observation", manifest, frozen)
    run = Run.load(directory)
    if run.backend != "codex":
        raise ValueError(f"Expected the event-audited backend in {name}")
    observe(directory, run, workers)
    commit(f"test(exp7): record {name} audited judgments", directory / "responses")
    if not decision.exists():
        optimize(name, feature)
    model = Grammar()
    if list(model.extensions) != read_json(decision)["selected"]["active"]:
        raise ValueError(f"Active profile differs from the recorded selection in {name}")
    commit(f"refactor(exp7): select {name} {feature}", HERE / "active.json", decision)
    write_json(report, score(directory, model))
    commit(f"test(exp7): score {name} {feature}", report)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    panels = load_panels()
    for number in range(args.first, args.last + 1):
        feature, pairs = panels[number]
        print(f"Starting round_{number:03}: {feature}", flush=True)
        run_round(number, feature, pairs, args.workers)


if __name__ == "__main__":
    main()
