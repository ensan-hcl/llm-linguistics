import argparse
import json
from pathlib import Path

from llm_linguistics.mdl import predict

from .evaluation.compare import compare


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare independent trilingual grammar archives.")
    commands = parser.add_subparsers(dest="command", required=True)
    evaluation = commands.add_parser("compare")
    evaluation.add_argument("--output", type=Path, required=True)
    evaluation.add_argument(
        "--only", choices=("separate", "preserved", "unified", "coverage", "expanded", "classifier")
    )
    inspect = commands.add_parser("predict")
    inspect.add_argument("archive", type=Path)
    inspect.add_argument("language", choices=("en", "ja", "zh"))
    inspect.add_argument("texts", nargs="+")
    args = parser.parse_args()
    if args.command == "compare":
        result = compare(args.output, args.only)
    else:
        decisions = predict(
            args.archive.read_bytes(), [(args.language, text) for text in args.texts]
        )
        result = [
            {"text": text, "accepted": decision}
            for text, decision in zip(args.texts, decisions, strict=True)
        ]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
