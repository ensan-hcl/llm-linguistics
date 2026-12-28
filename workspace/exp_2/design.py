import argparse
import random
from pathlib import Path

from llm_linguistics.collection import prepare
from llm_linguistics.data import Item, save_items, write_json

ROOT = Path(__file__).parent
SEED = 20261229


def design(
    source: Path = ROOT / "pairs.tsv", *, expected_pairs: int = 100, seed: int = SEED
) -> tuple[list[Item], dict]:
    pairs = [line.split("\t") for line in source.read_text().splitlines()]
    if (
        len(pairs) != expected_pairs
        or len({s for _, good, bad in pairs for s in (good, bad)}) != 2 * expected_pairs
    ):
        raise ValueError(f"Expected {expected_pairs} distinct pairs.")
    rng = random.Random(seed)
    opaque_ids = [f"j{i:03}" for i in range(1, 2 * expected_pairs + 1)]
    rng.shuffle(opaque_ids)
    items, metadata = [], {}
    for index, (condition, good, bad) in enumerate(pairs):
        for intended, sentence in ((True, good), (False, bad)):
            item_id = opaque_ids.pop()
            items.append(Item(item_id, sentence, condition))
            metadata[item_id] = {"pair": f"p{index + 1:03}", "intended": intended}
    rng.shuffle(items)
    return items, metadata


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "runs" / "terra_200")
    parser.add_argument("--batch-size", type=int, default=40)
    parser.add_argument("--pairs", type=Path, default=ROOT / "pairs.tsv")
    parser.add_argument("--expected-pairs", type=int, default=100)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    items, metadata = design(args.pairs, expected_pairs=args.expected_pairs, seed=args.seed)
    run = prepare(
        items,
        language="ja",
        variety="現代標準日本語",
        seed=args.seed,
        batch_size=args.batch_size,
        separate_groups={key: value["pair"] for key, value in metadata.items()},
    )
    run.save(args.output)
    save_items(args.output / "items.json", items)
    write_json(args.output / "design_labels.json", metadata)


if __name__ == "__main__":
    main()
