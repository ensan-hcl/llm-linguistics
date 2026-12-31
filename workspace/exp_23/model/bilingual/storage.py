import bz2
import json
import lzma
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from struct import Struct

from ..realization import realize

HEADER = Struct(">I")
ENCODINGS = ("utf-8", "utf-16-le", "gb18030", "shift_jis_2004")
NOUN_PLURAL = 1
VERB_AGREEMENT = 2
VERB_PAST = 4
VERB_PROGRESSIVE = 8
ADVERB_DERIVATION = 16
PAST_ADJECTIVE = 32
PROGRESSIVE_ADJECTIVE = 64


def lzma_filter(parameters: list[int]) -> dict[str, int]:
    lc, lp, pb = parameters
    return {"id": lzma.FILTER_LZMA1, "dict_size": 1 << 20, "lc": lc, "lp": lp, "pb": pb}


def read_groups(path: Path) -> tuple[list[list[str]], dict]:
    return decode_groups(path.read_bytes())


def decode_groups(data: bytes) -> tuple[list[list[str]], dict]:
    (length,) = HEADER.unpack_from(data)
    start = HEADER.size + length
    info = json.loads(data[HEADER.size : start])
    body = data[start:]
    codec, encoding, flags = info["format"]
    if codec == "raw":
        body = lzma.decompress(body, format=lzma.FORMAT_RAW, filters=[lzma_filter(info["lzma"])])
    elif codec == "xz":
        body = lzma.decompress(body)
    elif codec == "bz2":
        body = bz2.decompress(body)
    if "word_masks" in info:
        size = info["counts"][0] * info["index_width"]
        body, indexes = body[:-size], body[-size:]
        info["indexes"] = indexes
    records = body.decode(ENCODINGS[encoding]).split("\0") if body else []
    groups = []
    offset = 0
    for size in info["counts"]:
        previous = ""
        group = []
        for entry in records[offset : offset + size]:
            if flags & 2:
                prefix = ord(entry[0]) - 1
                if flags & 4:
                    suffix = ord(entry[1]) - 1
                    value = previous[:prefix] + entry[2:] + previous[len(previous) - suffix :]
                else:
                    value = previous[:prefix] + entry[1:]
            else:
                value = entry
            group.append(value[::-1] if flags & 1 else value)
            previous = value
        groups.append(group)
        offset += size
    if offset != len(records):
        raise ValueError("The stored groups do not match their counts.")
    return groups, info


def plural(word: str) -> str:
    if word.endswith(("s", "x", "z", "sh", "ch", "o")):
        return word + "es"
    if len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + "s"


def past_form(word: str) -> str:
    return realize(word, "d" if word.endswith("e") else "ed", joiner="")[0]


def progressive_form(word: str) -> str:
    stem = word if word.endswith("ee") else word.removesuffix("e")
    return realize(stem, "ing", joiner="")[0]


def adverb_form(word: str) -> str:
    if word.endswith("y"):
        return word[:-1] + "ily"
    if word.endswith("le"):
        return word[:-2] + "ly"
    return word + ("ally" if word.endswith("ic") else "ly")


DERIVATIONS = (
    (ADVERB_DERIVATION, "ADJ", "ADVERB", adverb_form),
    (PAST_ADJECTIVE, "V_BASE", "ADJ", past_form),
    (PROGRESSIVE_ADJECTIVE, "V_BASE", "ADJ", progressive_form),
)


def derived_forms(words: dict[str, int], tags: list[str]) -> dict[str, int]:
    flags = {tag: 1 << i for i, tag in enumerate(tags)}
    derived: dict[str, int] = defaultdict(int)
    for word, mask in words.items():
        marks = mask >> len(tags)
        if marks < ADVERB_DERIVATION:
            continue
        for family, _, target, generate in DERIVATIONS:
            if marks & family:
                derived[generate(word)] |= flags[target]
    return dict(derived)


VOWELS = "aeiou"
DOUBLED_CODA = 128


def regular_past(word: str, double_coda: bool, orthography: int) -> str:
    if double_coda:
        return word + word[-1] + "ed"
    if orthography and len(word) > 1 and word.endswith("y") and word[-2] not in VOWELS:
        return word[:-1] + "ied"
    if orthography and word.endswith("c"):
        return word + "ked"
    return past_form(word)


def regular_progressive(word: str, double_coda: bool, orthography: int) -> str:
    if double_coda:
        return word + word[-1] + "ing"
    if orthography and word.endswith("ie"):
        return word[:-2] + "ying"
    if orthography and word.endswith("c"):
        return word + "king"
    return progressive_form(word)


def inflections(
    words: dict[str, int], tags: list[str], families: int, orthography: int = 0
) -> Iterator[tuple[int, str, str, int]]:
    if not families:
        return
    flags = {tag: 1 << i for i, tag in enumerate(tags)}
    sources = [
        (
            flags.get(prefix + "_BASE", 0),
            flags.get(prefix + "_SG", 0),
            flags.get(prefix + "_PAST", 0) | flags.get(prefix + "_PART", 0),
            flags.get(prefix + "_ING", 0),
        )
        for prefix in ("V", "CONTROL", "LINK")
    ]
    noun = flags.get("N_SG", 0)
    noun_plural = flags.get("N_PL", 0)
    for word, mask in words.items():
        if families & NOUN_PLURAL and mask & noun:
            yield NOUN_PLURAL, word, plural(word), noun_plural
        double_coda = bool(orthography and (mask >> len(tags)) & DOUBLED_CODA)
        agreement_tags = past_tags = progressive_tags = 0
        for base, agreement, past, progressive in sources:
            if mask & base:
                agreement_tags |= agreement
                past_tags |= past
                progressive_tags |= progressive
        if families & VERB_AGREEMENT and agreement_tags:
            yield VERB_AGREEMENT, word, plural(word), agreement_tags
        if families & VERB_PAST and past_tags:
            yield VERB_PAST, word, regular_past(word, double_coda, orthography), past_tags
        if families & VERB_PROGRESSIVE and progressive_tags:
            yield (
                VERB_PROGRESSIVE,
                word,
                regular_progressive(word, double_coda, orthography),
                progressive_tags,
            )


def regular_forms(
    words: dict[str, int], tags: list[str], families: int, orthography: int = 0
) -> dict[str, int]:
    generated: dict[str, int] = defaultdict(int)
    for family, root, word, mask in inflections(words, tags, families, orthography):
        if not words[root] & (family << len(tags)):
            generated[word] |= mask
    return dict(generated)


def read_english(path: Path) -> dict[str, list[str]]:
    groups, info = read_groups(path)
    tags = info["tags"]
    masks: dict[str, int] = defaultdict(int)
    if "word_masks" in info:
        width = info["index_width"]
        for i, word in enumerate(groups[0]):
            index = int.from_bytes(info["indexes"][i * width : (i + 1) * width], "little")
            masks[word] = info["word_masks"][index]
    else:
        for mask, group in zip(info["masks"], groups, strict=True):
            for word in group:
                masks[word] |= mask
    for word, mask in derived_forms(masks, tags).items():
        masks[word] ^= mask
    for word, mask in regular_forms(masks, tags, info["morph"], info.get("orthography", 0)).items():
        masks[word] ^= mask
    return {
        word: [tag for i, tag in enumerate(tags) if mask & (1 << i)]
        for word, mask in masks.items()
        if mask & ((1 << len(tags)) - 1)
    }
