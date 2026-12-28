import argparse
from functools import partial
from itertools import product
from pathlib import Path

from llm_linguistics.data import Item, save_items, write_json
from llm_linguistics.theory import predict as predict_dataset

# Subject-verb agreement, with or without an intervening noun.
FRAMES = (
    (("key", "keys"), ("cabinet", "cabinets"), "on", "is", "are", "missing"),
    (("label", "labels"), ("bottle", "bottles"), "under", "is", "are", "dirty"),
)


def items() -> list[Item]:
    result = []
    for heads, attractors, prep, sg_verb, pl_verb, predicate in FRAMES:
        for head_number, attractor_number, verb_number in product((0, 1), (None, 0, 1), (0, 1)):
            subject = f"The {heads[head_number]}"
            if attractor_number is not None:
                subject += f" {prep} the {attractors[attractor_number]}"
            sentence = f"{subject} {(sg_verb, pl_verb)[verb_number]} {predicate}."
            condition = (
                "no_attractor"
                if attractor_number is None
                else "same_number"
                if attractor_number == head_number
                else "different_number"
            )
            result.append(Item(f"i{len(result) + 1:03}", sentence, condition))
    return result


def predict(sentence: str, *, nearest: bool) -> float:
    words = sentence.lower().split()
    verb_index = next(i for i, word in enumerate(words) if word in {"is", "are"})
    noun = words[verb_index - 1] if nearest else words[1]
    return float(noun.endswith("s") == (words[verb_index] == "are"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    directory = parser.parse_args().output
    dataset = items()
    save_items(directory / "items.json", dataset)
    write_json(
        directory / "predictions.json",
        predict_dataset(
            dataset,
            {
                "head_agreement": partial(predict, nearest=False),
                "nearest_noun": partial(predict, nearest=True),
                "uninformative": lambda _sentence: 0.5,
            },
        ),
    )


if __name__ == "__main__":
    main()
