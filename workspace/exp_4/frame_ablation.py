import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from llm_linguistics.collection import load_responses, pending
from llm_linguistics.data import Run, write_json

from .cycle import REPO, git, run_paths
from .grammar import FRAMES, Grammar

PAIRS = (("T", "Q"), ("P", "D"), ("X", "QH"))
PROBES: dict[str, tuple[dict[str, str], tuple[str, ...]]] = {
    "transfer_quote": ({}, ("X",)),
    "merged_transfer_quote": ({"QH": "X"}, ("X",)),
}


class MergedArguments(Grammar):
    def __init__(self, aliases: dict[str, str], extra_quote: tuple[str, ...] = ()) -> None:
        if (aliases.keys() | aliases.values()) - set(FRAMES):
            raise ValueError(f"Unknown frame in {aliases}")
        if aliases.keys() & aliases.values():
            raise ValueError(f"Frame mergers must point directly to retained frames: {aliases}")
        self.aliases = aliases
        self.quote_frames = Grammar.quote_frames.union(extra_quote)
        super().__init__()

    def _arguments(self, frame: str, polarity: str, *, controlled: bool = False) -> str:
        frame = self.aliases.get(frame, frame)
        return super()._arguments(frame, polarity, controlled=controlled)


def examples(paths: list[Path]) -> list[tuple[str, str, list[bool]]]:
    data = []
    for path in paths:
        run = Run.load(path)
        if pending(path, run):
            raise ValueError(f"Incomplete calibration run: {path}")
        responses = load_responses(path, run)
        label = path.relative_to(REPO).as_posix()
        data.extend(
            (label, item.sentence, [r.answers[item.id] for r in responses if item.id in r.answers])
            for item in run.items
        )
    return data


def evaluate(
    source: str,
    target: str,
    data: list[tuple[str, str, list[bool]]],
    reference: list[bool],
) -> dict:
    model = MergedArguments({source: target})
    predictions = [model.accepts(sentence) for _, sentence, _ in data]
    changes = [
        {"run": label, "sentence": sentence, "observed": observed, "from": before, "to": after}
        for (label, sentence, observed), before, after in zip(
            data, reference, predictions, strict=True
        )
        if before != after
    ]
    return {
        "source": source,
        "target": target,
        "argument_signatures": len(model._argument_table),
        "accuracy": mean(
            mean(value == actual for actual in observed)
            for (_, _, observed), value in zip(data, predictions, strict=True)
        ),
        "changes": changes,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    paths = [
        path for path in run_paths() if path.parent.name == "rounds" and path.name <= "round_004"
    ]
    data = examples(paths)
    model = Grammar()
    reference = [model.accepts(sentence) for _, sentence, _ in data]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending_results = [
            pool.submit(evaluate, source, target, data, reference)
            for pair in PAIRS
            for source, target in (pair, pair[::-1])
        ]
        candidates = []
        for future in pending_results:
            result = future.result()
            candidates.append(result)
            print(result["source"], result["target"], result["accuracy"], flush=True)
    write_json(
        args.output,
        {
            "revision": git("rev-parse", "HEAD"),
            "items": len(data),
            "reference": {
                "argument_signatures": len(model._argument_table),
                "accuracy": mean(
                    mean(value == actual for actual in observed)
                    for (_, _, observed), value in zip(data, reference, strict=True)
                ),
            },
            "candidates": candidates,
        },
    )


if __name__ == "__main__":
    main()
