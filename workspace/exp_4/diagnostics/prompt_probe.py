import argparse
from pathlib import Path
from statistics import mean

from llm_linguistics.collection import load_responses, pending, prepare
from llm_linguistics.data import Item, Run, read_json, write_json

from ..cycle import ROOT, git

PAIRS = {
    "wish_case": ("父は子どもに新聞を読んでほしい。", "父は子どもに新聞が読んでほしい。"),
    "after_te": (
        "弟が昼食を食べたあとで、母は水を飲んだ。",
        "弟が昼食を食べてあとで、母は水を飲んだ。",
    ),
    "handover_place": (
        "父は新しい資料を学校の窓口に渡した。",
        "学生はこの資料に教室の窓口を渡した。",
    ),
    "quotation": ("先生は弟に「手紙を読め」と教えた。", "先生は弟に「手紙を読め」と渡した。"),
    "decision_case": (
        "母は明日図書館で本を借りることにした。",
        "母は明日図書館で本を借りることがした。",
    ),
    "final_no": ("弟は図書館で何を読んだの？", "弟は図書館で何を読んでの？"),
    "counted_subject": ("学生が公園で4人走った。", "学生が公園で4冊走った。"),
    "copular_link": ("先生が公園で3人歩いた。", "荷物が公園で3人歩いた。"),
}
VARIANTS = ("direct", "acceptability")


def freeze(output: Path, repeats: int, seed: int, *, batching: bool = False) -> None:
    items = [
        Item(f"p{index:02}{side}", sentence, condition)
        for index, (condition, pair) in enumerate(PAIRS.items(), 1)
        for side, sentence in enumerate(pair, 1)
    ]
    conditions = (
        {"singleton": ("direct", 1), "batch": ("direct", len(PAIRS))}
        if batching
        else {variant: (variant, len(PAIRS)) for variant in VARIANTS}
    )
    for name, (variant, batch_size) in conditions.items():
        run = prepare(
            items,
            backend="codex",
            language="ja",
            variety="現代標準日本語",
            variant=variant,
            seed=seed,
            repeats=repeats,
            batch_size=batch_size,
            separate_groups={item.id: item.condition for item in items},
        )
        run.save(output / name)
    write_json(
        output / "design.json",
        {
            "revision": git("rev-parse", "HEAD"),
            "seed": seed,
            "repeats": repeats,
            "conditions": conditions,
        },
    )


def score(directory: Path) -> None:
    design = read_json(directory / "design.json")
    conditions = tuple(design.get("conditions", VARIANTS))
    first, second = conditions
    summary = {}
    for variant in conditions:
        path = directory / variant
        run = Run.load(path)
        if pending(path, run):
            raise ValueError(f"Incomplete probe: {path}")
        responses = load_responses(path, run)
        summary[variant] = {
            item.id: [r.answers[item.id] for r in responses if item.id in r.answers]
            for item in run.items
        }
    items = Run.load(directory / first).items
    rows = [
        {
            "sentence": item.sentence,
            "condition": item.condition,
            **{variant: summary[variant][item.id] for variant in conditions},
            f"{second}_minus_{first}": mean(summary[second][item.id])
            - mean(summary[first][item.id]),
        }
        for item in items
    ]
    write_json(directory / "report.json", {"items": rows})


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("command", choices=("freeze", "score"))
    cli.add_argument("name")
    cli.add_argument("--repeats", type=int, default=4)
    cli.add_argument("--seed", type=int, default=2026122913)
    cli.add_argument("--batching", action="store_true")
    args = cli.parse_args()
    directory = ROOT / "diagnostics" / args.name
    if args.command == "freeze":
        freeze(directory, args.repeats, args.seed, batching=args.batching)
    else:
        score(directory)


if __name__ == "__main__":
    main()
