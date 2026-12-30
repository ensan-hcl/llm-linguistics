import bz2
import json
import lzma
import zlib
from collections import defaultdict
from itertools import product

from .storage import ENCODINGS, HEADER, lzma_filter, regular_forms


def json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def member_bytes(data: bytes) -> int:
    # ZIP uses the same DEFLATE stream without the six-byte zlib wrapper.
    return len(zlib.compress(data, level=9)) - 6


def front_code(entries: list[str]) -> list[str]:
    previous = ""
    result = []
    for word in entries:
        prefix = 0
        for first, second in zip(previous, word, strict=False):
            if first != second:
                break
            prefix += 1
        result.append(chr(prefix + 1) + word[prefix:])
        previous = word
    return result


def encode_groups(groups: list[list[str]], metadata: dict, *, thorough: bool) -> bytes:
    best = b""
    best_size = float("inf")
    counts = list(map(len, groups))

    def consider(codec: str, encoding: int, flags: int, data: bytes, params: list[int]) -> None:
        nonlocal best, best_size
        info = json_bytes(
            {**metadata, "counts": counts, "format": [codec, encoding, flags], "lzma": params}
        )
        packed = HEADER.pack(len(info)) + info + data
        size = member_bytes(packed)
        if size < best_size:
            best, best_size = packed, size

    if any("\0" in word or not word for group in groups for word in group):
        raise ValueError("The group format requires nonempty entries without NUL.")
    for reverse, front in product((False, True), repeat=2):
        flags = int(reverse) + 2 * int(front)
        records = []
        for group in groups:
            entries = sorted(word[::-1] if reverse else word for word in group)
            records.extend(front_code(entries) if front else entries)
        text = "\0".join(records)
        for index, encoding in enumerate(ENCODINGS if thorough else ENCODINGS[:1]):
            source = text.encode(encoding)
            consider("xz", index, flags, lzma.compress(source), [])
            if thorough:
                consider("zip", index, flags, source, [])
                consider("bz2", index, flags, bz2.compress(source), [])
                for params in ([0, 0, 0], [2, 0, 0], [3, 0, 2], [1, 1, 1]):
                    options = {**lzma_filter(params), "mode": lzma.MODE_NORMAL, "nice_len": 273}
                    data = lzma.compress(source, format=lzma.FORMAT_RAW, filters=[options])
                    consider("raw", index, flags, data, params)
    return best


def english_groups(
    lexicon: dict[str, list[str]], families: int, *, individual_tags: bool
) -> tuple[list[list[str]], dict]:
    tags = sorted({tag for values in lexicon.values() for tag in values})
    flags = {tag: 1 << i for i, tag in enumerate(tags)}
    words = {word: sum(flags[tag] for tag in values) for word, values in lexicon.items()}
    generated = regular_forms(words, tags, families)
    for word, mask in generated.items():
        words[word] = words.get(word, 0) ^ mask
    groups: dict[int, list[str]] = defaultdict(list)
    for word, mask in words.items():
        if not mask:
            continue
        if individual_tags:
            for flag in flags.values():
                if mask & flag:
                    groups[flag].append(word)
        else:
            groups[mask].append(word)
    masks = sorted(groups)
    return [groups[mask] for mask in masks], {"tags": tags, "masks": masks, "morph": families}


def reduce_japanese(forms: dict[str, list[str]]) -> dict[str, list[str]]:
    """Drop a suffix when it makes the same decision as its nearest shorter suffix."""
    decisions = {stem: False for stem in forms["na"] if len(stem) >= 2}
    decisions.update({stem: True for stem in forms["i"] if len(stem) >= 2})
    kept = {}
    for stem, decision in sorted(decisions.items(), key=lambda row: (len(row[0]), row[0])):
        shorter = suffix_decision(stem[1:], kept)
        if decision != shorter:
            kept[stem] = decision
    if any(suffix_decision(stem, kept) != decision for stem, decision in decisions.items()):
        raise ValueError("Suffix reduction changed a Japanese lexical decision.")
    return {
        "na": sorted(stem for stem, accept in kept.items() if not accept),
        "i": sorted(stem for stem, accept in kept.items() if accept),
    }


def suffix_decision(text: str, decisions: dict[str, bool]) -> bool:
    for start in range(len(text) - 1):
        suffix = text[start:]
        if suffix in decisions:
            return decisions[suffix]
    return True
