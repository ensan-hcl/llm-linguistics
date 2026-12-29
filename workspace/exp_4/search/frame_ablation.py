import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from llm_linguistics.data import write_json

from ..cycle import git, run_paths
from ..grammar import Grammar
from ..probes.frame_merge import MergedArguments
from .evaluation import examples

PAIRS = (("T", "Q"), ("P", "D"), ("X", "Q"))
PROBES: dict[str, tuple[dict[str, str], tuple[str, ...]]] = {
    "generic_transfer": ({"X": "Q"}, ()),
    "general_quote": ({"T": "Q"}, ()),
}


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
