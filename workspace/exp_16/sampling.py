import json
from collections.abc import Iterable, Iterator
from hashlib import sha256
from pathlib import Path
from random import Random
from unicodedata import normalize
from zipfile import ZipFile

from llm_linguistics.data import Item

VARIETIES = {"en": "standard contemporary English", "ja": "現代標準日本語"}
SOURCE_HASHES = {
    "en": "172a1a714d72e72a89e8384dd531483f3d0f8a9aee3d33dccaf7992d8cecbb73",
    "ja": "c665f8a8b371b34c3c8947cde3670637cf0403ac7529ba8bb62370d07f008396",
}
PER_LANGUAGE = 50
SEED = 160052


def key(text: str) -> str:
    return " ".join(normalize("NFKC", text).casefold().split()).rstrip(".?!。")


def blimp(path: Path) -> Iterator[tuple[str, str]]:
    with ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not (name.startswith("data/") and name.endswith(".jsonl")):
                continue
            with archive.open(name) as file:
                for line in file:
                    row = json.loads(line)
                    condition = Path(name).stem
                    yield row["sentence_good"], condition
                    yield row["sentence_bad"], condition


def jcola(path: Path) -> Iterator[tuple[str, str]]:
    with path.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            yield row["sentence"], "jcola"


def pool(language: str, path: Path) -> dict[str, tuple[str, str]]:
    if sha256(path.read_bytes()).hexdigest() != SOURCE_HASHES[language]:
        raise ValueError(f"Unexpected {language} source snapshot: {path}")
    rows = blimp(path) if language == "en" else jcola(path)
    unique = {}
    for text, condition in rows:
        if candidate := key(text):
            unique.setdefault(candidate, (text, condition))
    return unique


def sample(
    items: dict[str, tuple[str, str]], seen: Iterable[str], round_number: int, language: str
) -> list[Item]:
    available = sorted(items.keys() - set(seen))
    seed = SEED + 2 * round_number + (language == "ja")
    selected = Random(seed).sample(available, PER_LANGUAGE)
    return [Item(sha256(item.encode()).hexdigest()[:12], *items[item]) for item in selected]
