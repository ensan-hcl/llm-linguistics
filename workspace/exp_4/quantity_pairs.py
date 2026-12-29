import argparse
from itertools import product
from random import Random

from llm_linguistics.data import Run, write_json

from .cycle import ROOT, run_paths
from .grammar import Grammar

HUMANS = ("子ども", "学生", "生徒", "先生", "友達")
LOCATIONS = ("教室で", "公園で", "学校で", "庭で", "部屋で")
NUMBERS = ("2", "3", "4", "１２", "十五")
MOVEMENT = ("歩いた", "走った", "遊んだ", "勉強した", "眠った")


def pool() -> dict[str, list[tuple[str, str]]]:
    return {
        "floating_subject": [
            (f"{human}が{location}{number}人{verb}。", f"{human}が{location}{number}冊{verb}。")
            for human, location, number, verb in product(HUMANS, LOCATIONS, NUMBERS, MOVEMENT)
        ],
        "counted_object": [
            (
                f"{human}は{location}本を{number}冊{verb}。",
                f"{human}は{location}本を{number}羽{verb}。",
            )
            for human, location, number, verb in product(
                HUMANS, ("図書館で", "学校で", "部屋で"), NUMBERS, ("読んだ", "借りた", "見た")
            )
        ],
        "duration": [
            (f"{human}は{location}{number}時間{verb}。", f"{human}は{location}{number}冊{verb}。")
            for human, location, number, verb in product(HUMANS, LOCATIONS, NUMBERS, MOVEMENT)
        ],
        "nominal_count": [
            (f"{number}人の{human}が{location}{verb}。", f"{number}冊の{human}が{location}{verb}。")
            for human, location, number, verb in product(HUMANS, LOCATIONS, NUMBERS, MOVEMENT)
        ],
    }


def prepare(round_name: str, seed: int, per_family: int) -> None:
    if per_family < 1:
        raise ValueError("Sample size must be positive.")
    available = pool()
    random = Random(seed)
    seen = {
        Grammar.normalize(item.sentence) for path in run_paths() for item in Run.load(path).items
    }
    proposals = []
    for phenomenon, pairs in available.items():
        random.shuffle(pairs)
        count = 0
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
                    "rationale": "Seeded substitution of a counter at the same syntactic position.",
                }
            )
            count += 1
            if count == per_family:
                break
        if count < per_family:
            raise ValueError(f"Insufficient unused contrasts for {phenomenon}")
    write_json(ROOT / "proposals" / round_name / "quantity_templates.json", proposals)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("round")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--per-family", type=int, default=8)
    args = parser.parse_args()
    prepare(args.round, args.seed, args.per_family)


if __name__ == "__main__":
    main()
