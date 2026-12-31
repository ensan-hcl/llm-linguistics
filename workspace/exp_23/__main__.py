import argparse
import json
from pathlib import Path

from llm_linguistics.mdl import predict

from .evaluation.compare import compare
from .evaluation.incremental import snapshot, stages


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare independent trilingual grammar archives.")
    commands = parser.add_subparsers(dest="command", required=True)
    evaluation = commands.add_parser("compare")
    evaluation.add_argument("--output", type=Path, required=True)
    evaluation.add_argument(
        "--only", choices=("separate", "preserved", "unified", "coverage", "expanded", "classifier")
    )
    checkpoint = commands.add_parser("checkpoint")
    checkpoint.add_argument("archive", type=Path)
    checkpoint.add_argument("--recode-lexicon", action="store_true")
    optimize = commands.add_parser("optimize")
    optimize.add_argument("stages", type=Path, nargs="+")
    optimize.add_argument("--output", type=Path, required=True)
    inspect = commands.add_parser("predict")
    inspect.add_argument("archive", type=Path)
    inspect.add_argument("language", choices=("en", "ja", "zh"))
    inspect.add_argument("texts", nargs="+")
    args = parser.parse_args()
    if args.command == "compare":
        result = compare(args.output, args.only)
    elif args.command == "checkpoint":
        archive, lexicon = snapshot(recode_lexicon=args.recode_lexicon)
        args.archive.write_bytes(archive)
        result = {"archive": str(args.archive), "lexicon": lexicon}
    elif args.command == "optimize":
        result = stages(args.stages, args.output)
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
