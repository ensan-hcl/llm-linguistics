import argparse
import json
from pathlib import Path

from llm_linguistics.mdl import predict

from .cycle import HERE, LANGUAGE


def main() -> None:
    parser = argparse.ArgumentParser(description="Query a fitted standalone Mandarin grammar.")
    parser.add_argument("text", nargs="+")
    parser.add_argument("--cycle", type=int, help="Use the fitted archive from this cycle.")
    parser.add_argument("--output", type=Path, default=HERE, help="Read this experiment directory.")
    args = parser.parse_args()
    rounds = args.output / "rounds"
    if args.cycle is None:
        complete = sorted(path.parent for path in rounds.glob("*/score.json"))
        if not complete:
            parser.error("No Mandarin grammar has completed a collection cycle yet.")
        directory = complete[-1]
    else:
        directory = rounds / f"{args.cycle:02}"
        if not (directory / "score.json").is_file():
            parser.error(f"Cycle {args.cycle} is incomplete.")
    predictions = predict(
        (directory / "after.zip").read_bytes(), [(LANGUAGE, sentence) for sentence in args.text]
    )
    print(
        json.dumps(
            [
                {"text": text, "accepted": accepted}
                for text, accepted in zip(args.text, predictions, strict=True)
            ],
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
