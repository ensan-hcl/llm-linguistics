import bz2
import json
import lzma
from collections import defaultdict
from pathlib import Path
from struct import Struct

HEADER = Struct(">I")
ENCODINGS = ("utf-8", "utf-16-le")
NOUN_PLURAL = 1
VERB_AGREEMENT = 2
VERB_PAST = 4
VERB_PROGRESSIVE = 8


def lzma_filter(parameters: list[int]) -> dict[str, int]:
    lc, lp, pb = parameters
    return {"id": lzma.FILTER_LZMA1, "dict_size": 1 << 20, "lc": lc, "lp": lp, "pb": pb}


def read_groups(path: Path) -> tuple[list[list[str]], dict]:
    data = path.read_bytes()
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
    records = body.decode(ENCODINGS[encoding]).split("\0") if body else []
    groups = []
    offset = 0
    for size in info["counts"]:
        previous = ""
        group = []
        for entry in records[offset : offset + size]:
            value = previous[: ord(entry[0]) - 1] + entry[1:] if flags & 2 else entry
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


def regular_forms(words: dict[str, int], tags: list[str], families: int) -> dict[str, int]:
    if not families:
        return {}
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
    generated: dict[str, int] = defaultdict(int)
    for word, mask in words.items():
        if families & NOUN_PLURAL and mask & noun:
            generated[plural(word)] |= noun_plural
        for base, agreement, past, progressive in sources:
            if not mask & base:
                continue
            if families & VERB_AGREEMENT and agreement:
                generated[plural(word)] |= agreement
            if families & VERB_PAST and past:
                generated[word + ("d" if word.endswith("e") else "ed")] |= past
            if families & VERB_PROGRESSIVE and progressive:
                stem = word if word.endswith("ee") else word.removesuffix("e")
                generated[stem + "ing"] |= progressive
    return dict(generated)


def read_english(path: Path) -> dict[str, list[str]]:
    groups, info = read_groups(path)
    tags = info["tags"]
    masks: dict[str, int] = defaultdict(int)
    for mask, group in zip(info["masks"], groups, strict=True):
        for word in group:
            masks[word] |= mask
    for word, mask in regular_forms(masks, tags, info["morph"]).items():
        masks[word] ^= mask
    return {
        word: [tag for i, tag in enumerate(tags) if mask & (1 << i)]
        for word, mask in masks.items()
        if mask
    }
