import argparse
import subprocess
from collections import defaultdict
from pathlib import Path
from random import Random

from llm_linguistics.data import Run, parse_json, write_json
from workspace.exp_3.grammar import Grammar as Reference

from .cycle import ROOT, run_paths

DATA = Path("data/validated/validated_minimal_pairs.jsonl")
URL = "https://github.com/osekilab/JBLiMP"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"


def prepare(source: Path, round_name: str, seed: int, per_phenomenon: int = 1) -> None:
    if per_phenomenon < 1:
        raise ValueError("The per-phenomenon sample size must be positive.")
    output = ROOT / "proposals" / round_name
    revision = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    grammar = Reference()
    used = {
        grammar.normalize(item.sentence) for path in run_paths() for item in Run.load(path).items
    }
    covered: list[dict] = []
    groups: dict[str, list[dict]] = defaultdict(list)
    for line in (source / DATA).read_text(encoding="utf-8").splitlines():
        row = parse_json(line)
        good, bad = row["good_sentence"], row["bad_sentence"]
        keys = {grammar.normalize(good), grammar.normalize(bad)}
        if len(keys) != 2 or keys & used:
            continue
        used.update(keys)
        proposal = {
            "phenomenon": row["phenomenon"],
            "good": good,
            "bad": bad,
            "rationale": f"JBLiMP validated pair {row['ID']} at {revision}.",
        }
        if grammar.segmentable(good) and grammar.segmentable(bad):
            covered.append(proposal)
        else:
            groups[row["phenomenon"]].append(proposal)
    random = Random(seed)
    stratified = [
        proposal
        for category in sorted(groups)
        for proposal in random.sample(groups[category], min(per_phenomenon, len(groups[category])))
    ]
    if covered:
        write_json(output / "jblimp_covered.json", covered)
    write_json(output / "jblimp_stratified.json", stratified)
    (output / "SOURCE.md").write_text(
        f"# JBLiMP\n\nTaiga Someya and Yohei Oseki (2023), JBLiMP. "
        f"[Source data]({URL}/blob/{revision}/{DATA}) · [CC BY-SA 4.0]({LICENSE}).\n\n"
        "The two JSON files contain unchanged sentences from the validated dataset "
        "and are distributed under CC BY-SA 4.0. The same attribution and license "
        "apply to the copied sentences in this round's manifest and reports.\n\n"
        "Selection removed pairs with previously observed or repeated normalized "
        "sentences. The covered stratum contains every eligible pair whose two "
        "sentences are segmentable by exp3. The other stratum samples up to "
        f"{per_phenomenon} remaining pairs per phenomenon with seed `{seed}`. "
        "The original labels are proposals.\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("round")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--per-phenomenon", type=int, default=1)
    args = parser.parse_args()
    prepare(args.source, args.round, args.seed, args.per_phenomenon)


if __name__ == "__main__":
    main()
