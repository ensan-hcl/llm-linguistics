import re
from unicodedata import normalize
from zlib import crc32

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


def english_shape(word: str) -> str:
    if word in FUNCTION_WORDS or not word.isalpha():
        return word
    for suffix in ("ing", "ed", "ly", "s"):
        if len(word) > len(suffix) + 1 and word.endswith(suffix):
            return ":" + suffix
    return ":stem"


def features(text: str, lang: str, width: int) -> set[int]:
    text = normalize("NFKC", text).casefold().replace("’", "'")
    if lang != "en":
        text = "".join(text.split())
        units = list(text) if lang == "zh" else JAPANESE_UNITS.findall(text)
        function_zh = set("的了在把被是否没和跟过着呢吧吗从为哪谁何不有给去到得")
        shape = [
            unit
            if lang == "zh" and unit in function_zh
            else ":kanji"
            if "一" <= unit[0] <= "鿿"
            else ":kata"
            if "ァ" <= unit[0] <= "ヿ"
            else unit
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
