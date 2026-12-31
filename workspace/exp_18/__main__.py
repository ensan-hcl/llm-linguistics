import argparse
import json
from pathlib import Path

from .evaluation.compare import compare
from .experiment import probes


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the bilingual construction grammar.")
    commands = parser.add_subparsers(dest="command", required=True)
    comparison = commands.add_parser("compare")
    comparison.add_argument("--fit", action="store_true")
    holdout = commands.add_parser("holdout")
    holdout.add_argument("action", choices=("freeze", "collect", "score"))
    holdout.add_argument("--directory", type=Path, default=probes.OBSERVATIONS / "holdout_01")
    holdout.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.command == "compare":
        result = compare(fit=args.fit)
    elif args.action == "freeze":
        result = probes.freeze(args.directory)
    else:
        if args.action == "collect":
            probes.collect(args.directory, workers=args.workers)
        result = probes.score(args.directory)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
