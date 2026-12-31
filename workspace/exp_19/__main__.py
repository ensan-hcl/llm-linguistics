import argparse
import json
from pathlib import Path

from .evaluation.compare import compare
from .evaluation.constant_control import compare_constants
from .evaluation.sensitivity import compare_sensitivity
from .experiment import probes
from .experiment.train import MODEL, PROFILES, train
from .model import Grammar


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test grammaticality as resistance to local repairs."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    trainer = commands.add_parser("train")
    trainer.add_argument("--profile", choices=PROFILES, default="compact")
    trainer.add_argument("--output", type=Path, default=MODEL / "field.bz2")
    evaluation = commands.add_parser("compare")
    evaluation.add_argument("--fit", action="store_true")
    commands.add_parser("constant-controls")
    sensitivity = commands.add_parser("sensitivity")
    sensitivity.add_argument("wide_field", type=Path)
    inspector = commands.add_parser("inspect")
    inspector.add_argument("text")
    holdout = commands.add_parser("probe")
    holdout.add_argument("action", choices=("freeze", "collect", "score"))
    holdout.add_argument("--directory", type=Path, default=probes.OBSERVATIONS / "probe_01")
    holdout.add_argument("--workers", default=4, type=int)
    args = parser.parse_args()
    if args.command == "train":
        result = train(args.profile, args.output)
    elif args.command == "compare":
        result = compare(fit=args.fit)
    elif args.command == "constant-controls":
        result = compare_constants()
    elif args.command == "sensitivity":
        result = compare_sensitivity(args.wide_field)
    elif args.command == "inspect":
        result = Grammar().inspect(args.text)
    elif args.action == "freeze":
        result = probes.freeze(args.directory)
    else:
        if args.action == "collect":
            probes.collect(args.directory, args.workers)
        result = probes.score(args.directory)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
