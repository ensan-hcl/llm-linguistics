from argparse import ArgumentParser
from pathlib import Path

from .evaluation.compare import compare


def main() -> None:
    parser = ArgumentParser(description="Compare exp24 rule compilations against exp23.")
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    result = compare(options.output)
    print(f"Replayed {result['replayed_texts_per_archive']:,} texts per archive.")
    for stage, report in result["stages"].items():
        if scores := report.get("best"):
            exact = scores["exact"]["mdl_bytes"]
            fingerprint = scores["fingerprint"]["mdl_bytes"]
            print(f"{stage:>14} {exact:>12,.2f} B {fingerprint:>12,.2f} B")
        else:
            print(f"{stage:>14} changed {report['prerepair_differences']} predictions.")


if __name__ == "__main__":
    main()
