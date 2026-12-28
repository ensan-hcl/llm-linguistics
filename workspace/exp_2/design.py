import argparse
import random
from pathlib import Path

from llm_linguistics.collection import prepare
from llm_linguistics.data import Item, save_items, write_json

ROOT = Path(__file__).parent
SEED = 20261229


def design() -> tuple[list[Item], dict]:
    pairs = [line.split("\t") for line in (ROOT / "pairs.tsv").read_text().splitlines()]
    if len(pairs) != 100 or len({s for _, good, bad in pairs for s in (good, bad)}) != 200:
        raise ValueError("Expected 100 distinct pairs (200 distinct sentences).")
    rng = random.Random(SEED)
    opaque_ids = [f"j{i:03}" for i in range(1, 201)]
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
    args = parser.parse_args()
    items, metadata = design()
    run = prepare(
        items,
        language="ja",
        variety="現代標準日本語",
        seed=SEED,
        batch_size=args.batch_size,
        separate_groups={key: value["pair"] for key, value in metadata.items()},
    )
    run.save(args.output)
    save_items(args.output / "items.json", items)
    write_json(args.output / "design_labels.json", metadata)


if __name__ == "__main__":
    main()
