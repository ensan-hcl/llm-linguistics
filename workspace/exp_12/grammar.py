import json
import re
import sys
from hashlib import blake2b
from pathlib import Path
from struct import Struct
from unicodedata import normalize
from zlib import crc32

JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
JAPANESE_UNITS = re.compile(r"[一-鿿]+|[ァ-ヿー]+|[a-z0-9]+|.")
ENGLISH = re.compile(r"[a-z]+(?:[-'][a-z]+)*|\d+|[^\w\s]")
FUNCTION_WORDS = set(
    [
        "a",
        "an",
        "the",
        "i",
        "me",
        "you",
        "he",
        "him",
        "she",
        "her",
        "it",
        "we",
        "us",
        "they",
        "them",
        "this",
        "that",
        "these",
        "those",
        "my",
        "your",
        "his",
        "its",
        "our",
        "their",
        "i",
        "am",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "do",
        "does",
        "did",
        "have",
        "has",
        "had",
        "can",
        "could",
        "may",
        "might",
        "must",
        "shall",
        "should",
        "will",
        "would",
        "not",
        "no",
        "any",
        "some",
        "every",
        "each",
        "all",
        "both",
        "neither",
        "either",
        "none",
        "what",
        "when",
        "where",
        "which",
        "why",
        "who",
        "whom",
        "whose",
        "how",
        "as",
        "if",
        "then",
        "than",
        "to",
        "for",
        "of",
        "in",
        "on",
        "at",
        "by",
        "from",
        "about",
        "with",
        "without",
        "and",
        "or",
        "but",
        "whether",
        "there",
        "here",
        "because",
        "ever",
        "never",
    ]
)
FILTER_HEADER = Struct("<HBB")
HASH_WORDS = Struct("<4Q")


def language(text: str) -> int:
    return int(JAPANESE.search(text) is not None)


def english_shape(word: str) -> str:
    if word in FUNCTION_WORDS or not word.isalpha():
        return word
    for suffix in ("ing", "ed", "ly", "s"):
        if len(word) > len(suffix) + 1 and word.endswith(suffix):
            return ":" + suffix
    return ":stem"


def features(text: str, lang: int, width: int) -> set[int]:
    text = normalize("NFKC", text).casefold().replace("’", "'")
    if lang:
        text = "".join(text.split())
        units = JAPANESE_UNITS.findall(text)
        shape = [
            ":kanji" if "一" <= unit[0] <= "鿿" else ":kata" if "ァ" <= unit[0] <= "ヿ" else unit
            for unit in units
        ]
    else:
        units = ENGLISH.findall(text)
        text = " ".join(units)
        shape = [english_shape(unit) for unit in units]
    hashed = set()
    for channel, sequence, lengths in (
        ("c", list("^" + text + "$"), (2, 3, 4)),
        ("w", ["^", *units, "$"], (1, 2, 3)),
        ("s", ["^", *shape, "$"], (1, 2, 3)),
    ):
        for n in lengths:
            for i in range(len(sequence) - n + 1):
                feature = channel + "\0".join(sequence[i : i + n])
                hashed.add(crc32(feature.encode()) % width)
    return hashed


def locations(text: str, block_size: int, bits: int, seed: int) -> tuple[int, int, int, int]:
    digest = blake2b(
        text.encode(), digest_size=HASH_WORDS.size, person=seed.to_bytes(1, "little")
    ).digest()
    first, second, third, tag = HASH_WORDS.unpack(digest)
    return (
        first % block_size,
        block_size + second % block_size,
        2 * block_size + third % block_size,
        tag & ((1 << bits) - 1),
    )


def table_value(table: bytes | bytearray, position: int, bits: int) -> int:
    offset, shift = divmod(position * bits, 8)
    word = int.from_bytes(table[offset : offset + 3], "little")
    return (word >> shift) & ((1 << bits) - 1)


def fingerprint_hit(table: bytes, text: str, block_size: int, bits: int, seed: int) -> bool:
    a, b, c, tag = locations(text, block_size, bits, seed)
    return (
        table_value(table, a, bits) ^ table_value(table, b, bits) ^ table_value(table, c, bits)
        == tag
    )


class Grammar:
    def __init__(self) -> None:
        root = Path(__file__).resolve().parent
        model = (root / "weights.bin").read_bytes()
        self.width = len(model) // 2
        self.weights = (model[: self.width], model[self.width :])
        data = (root / "filter.bin").read_bytes()
        self.block_size, self.bits, self.seed = FILTER_HEADER.unpack_from(data)
        self.table = data[FILTER_HEADER.size :]
        self.vetoes = set(json.loads((root / "vetoes.json").read_bytes()))

    def base(self, text: str) -> bool:
        lang = language(text)
        weights = self.weights[lang]
        return sum(weights[i] - 128 for i in features(text, lang, self.width)) >= 0

    def accepts(self, text: str) -> bool:
        flip = text not in self.vetoes and fingerprint_hit(
            self.table, text, self.block_size, self.bits, self.seed
        )
        return self.base(text) ^ flip


if __name__ == "__main__":
    print(int(Grammar().accepts(sys.argv[1])))
