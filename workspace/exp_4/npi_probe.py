import argparse
from itertools import product
from random import Random

from llm_linguistics.data import Run, write_json

from .cycle import ROOT, run_paths
from .grammar import Grammar


class FreeNPIOrder(Grammar):
    ordered_npi = False


def examples() -> dict[str, list[tuple[str, str]]]:
    people = ("父", "母", "弟", "先生", "学生", "友達")
    return {
        "negative_object_before_explicit_topic": [
            (f"何も{person}は{negative}。", f"何も{person}は{positive}。")
            for person, (negative, positive) in product(
                people, (("読まなかった", "読んだ"), ("書かなかった", "書いた"))
            )
        ],
        "negative_recipient_before_explicit_topic": [
            (f"誰にも{person}は{negative}。", f"誰にも{person}は{positive}。")
            for person, (negative, positive) in product(
                people,
                (
                    ("荷物を送らなかった", "荷物を送った"),
                    ("話さなかった", "話した"),
                    ("電話しなかった", "電話した"),
                ),
            )
        ],
        "embedded_object_with_local_negation": [
            (
                f"何も{negative}{person}は{matrix}。",
                f"何も{positive}{person}は{matrix_negative}。",
            )
            for person, (negative, positive), (matrix, matrix_negative) in product(
                ("学生", "子ども", "先生", "人"),
                (
                    ("読まなかった", "読んだ"),
                    ("食べなかった", "食べた"),
                    ("書かなかった", "書いた"),
                ),
                (("来た", "来なかった"), ("帰った", "帰らなかった"), ("眠った", "眠らなかった")),
            )
        ],
        "negative_subject_after_topic": [
            (f"{location}には誰も{negative}。", f"{location}には誰も{positive}。")
            for location, (negative, positive) in product(
                ("学校", "図書館", "病院", "教室", "公園", "店"),
                (("来なかった", "来た"), ("いなかった", "いた")),
            )
        ],
    }


def prepare(round_name: str, seed: int, count: int) -> None:
    seen = {
        Grammar.normalize(item.sentence) for path in run_paths() for item in Run.load(path).items
    }
    random = Random(seed)
    proposals = []
    for phenomenon, pairs in examples().items():
        random.shuffle(pairs)
        added = 0
        for good, bad in pairs:
            keys = {Grammar.normalize(good), Grammar.normalize(bad)}
            if keys & seen:
                continue
            seen.update(keys)
            proposals.append(
                {
                    "phenomenon": phenomenon,
                    "good": good,
                    "bad": bad,
                    "rationale": "Seeded contrast of polarity-item order and local negation.",
                }
            )
            added += 1
            if added == count:
                break
        if added != count:
            raise ValueError(f"Insufficient new pairs for {phenomenon}")
    write_json(ROOT / "proposals" / round_name / "npi_templates.json", proposals)


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("round")
    cli.add_argument("--seed", type=int, required=True)
    cli.add_argument("--per-family", type=int, default=4)
    args = cli.parse_args()
    prepare(args.round, args.seed, args.per_family)


if __name__ == "__main__":
    main()
