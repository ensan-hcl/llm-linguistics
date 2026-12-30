import argparse
import json
import sys
from pathlib import Path

from .analysis.coverage import compare_coverage
from .analysis.errors import inspect_sentence
from .evaluation.archive import PACKAGE, bundle_package, pack_model, parse_candidates
from .evaluation.candidates import compare_candidates
from .evaluation.replay import compare_packing, verify_model, verify_replay
from .experiment import cycle
from .model import Grammar


def main() -> None:
    parser = argparse.ArgumentParser(description="Run or verify the exp17 grammar experiment.")
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("--probes", type=Path, help="Additional texts, one per line.")
    verify.add_argument("--require-equivalence", action="store_true")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("text")
    coverage = commands.add_parser("coverage")
    coverage.add_argument("--structural", action="store_true")
    commands.add_parser("packing")
    compare = commands.add_parser("compare")
    compare.add_argument("candidates", nargs="+", metavar="NAME=MODEL_DIRECTORY")
    compare.add_argument("--output", type=Path)
    compare.add_argument("--normalized", action="store_true")
    pack = commands.add_parser("pack")
    pack.add_argument("output", type=Path)
    pack.add_argument("--source", type=Path)
    pack.add_argument("--bundle", action="store_true")
    cycle.configure(commands.add_parser("cycle"))
    args = parser.parse_args()
    if args.command == "verify":
        probes = args.probes.read_text(encoding="utf-8").splitlines() if args.probes else []
        result = {
            "model": verify_model(probes, require_equivalence=args.require_equivalence),
            "historical_replay": verify_replay(),
        }
    elif args.command == "inspect":
        result = inspect_sentence(Grammar(), args.text)
    elif args.command == "coverage":
        result = compare_coverage(structural=args.structural)
    elif args.command == "packing":
        result = compare_packing()
    elif args.command == "compare":
        result = compare_candidates(
            parse_candidates(args.candidates), args.output, normalized=args.normalized
        )
    elif args.command == "pack":
        archive = pack_model(args.source) if args.source else pack_model()
        if args.bundle:
            archive = bundle_package(archive, PACKAGE)
        args.output.write_bytes(archive)
        return
    else:
        cycle.run(args)
        return
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
