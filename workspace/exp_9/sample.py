import argparse
import json
from collections.abc import Iterable, Iterator
from hashlib import sha256
from pathlib import Path
from random import Random
from unicodedata import normalize
from zipfile import ZipFile

from llm_linguistics.collection import prepare
from llm_linguistics.data import Item, Run, write_json

HERE = Path(__file__).resolve().parent
PER_LANGUAGE = 250
SEED = 90719
PANEL_DIRECTORIES = ("rounds", "heldout", "heldout_3")
SOURCES = {
    "en": {
        "url": "https://github.com/alexwarstadt/blimp/tree/3e56b06fcabca9b30822fc66435fca6b1aa40bb1",
        "file": "BLiMP.zip",
        "sha256": "172a1a714d72e72a89e8384dd531483f3d0f8a9aee3d33dccaf7992d8cecbb73",
        "license": "https://creativecommons.org/licenses/by/4.0/",
    },
    "ja": {
        "url": "https://github.com/osekilab/JCoLA/tree/736d9eef3af04bb17e4cf59adf01325973234ff9",
        "file": "in_domain_train-v1.0.json",
        "sha256": "c665f8a8b371b34c3c8947cde3670637cf0403ac7529ba8bb62370d07f008396",
        "license": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
}


def blimp(path: Path) -> Iterator[tuple[str, str]]:
    with ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not (name.startswith("data/") and name.endswith(".jsonl")):
                continue
            with archive.open(name) as file:
                for line in file:
                    row = json.loads(line)
                    for field in ("sentence_good", "sentence_bad"):
                        yield row[field], f"{name}/{row['pairID']}"


def jcola(path: Path) -> Iterator[tuple[str, str]]:
    with path.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            yield row["sentence"], str(row["uid"])


def sentence_key(sentence: str) -> str:
    return " ".join(normalize("NFKC", sentence).casefold().split()).rstrip(".?!。")


def sample_rows(
    rows: Iterable[tuple[str, str]], excluded: set[str], seed: int
) -> tuple[list[tuple[str, str]], int]:
    unique: dict[str, tuple[str, str]] = {}
    for sentence, source in rows:
        key = sentence_key(sentence)
        if key and key not in excluded:
            unique.setdefault(key, (sentence, source))
    return Random(seed).sample([unique[key] for key in sorted(unique)], PER_LANGUAGE), len(unique)


def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze the random bilingual panel for exp9.")
    parser.add_argument("blimp_zip", type=Path)
    parser.add_argument("jcola_train_json", type=Path)
    panels = parser.add_mutually_exclusive_group()
    panels.add_argument("--held-out", action="store_true")
    panels.add_argument("--third-panel", action="store_true")
    args = parser.parse_args()
    panel = 2 if args.third_panel else int(args.held_out)
    output = HERE / PANEL_DIRECTORIES[panel]
    if any((output / language / "manifest.json").exists() for language in SOURCES):
        raise ValueError(f"A panel already exists in {output}")
    known: dict[str, set[str]] = {"en": set(), "ja": set()}
    for manifest in sorted(HERE.parent.glob("exp_*/**/manifest.json")):
        if panel or not manifest.is_relative_to(HERE):
            run = Run.load(manifest.parent)
            known[run.language].update(sentence_key(item.sentence) for item in run.items)

    first_seed = SEED + 2 * panel
    for language, path, read, variety, seed in (
        ("en", args.blimp_zip, blimp, "standard contemporary English", first_seed),
        ("ja", args.jcola_train_json, jcola, "現代標準日本語", first_seed + 1),
    ):
        source = SOURCES[language]
        if sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"Wrong source snapshot for {language}: {path}")
        selected, pool = sample_rows(read(path), known[language], seed)
        items = [
            Item(f"s{index:03d}", sentence, "random_corpus_sample")
            for index, (sentence, _) in enumerate(selected, start=1)
        ]
        directory = output / language
        prepare(
            items,
            backend="codex",
            language=language,
            variety=variety,
            seed=seed,
            batch_size=10,
        ).save(directory)
        write_json(
            directory / "provenance.json",
            {
                **source,
                "seed": seed,
                "eligible_unique_sentences": pool,
                "source_rows": {
                    item.id: row for item, (_, row) in zip(items, selected, strict=True)
                },
            },
        )


if __name__ == "__main__":
    main()
