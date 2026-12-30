import bz2
import json
import lzma
import zlib
from collections import defaultdict
from itertools import product

from .seed.storage import (
    DERIVATIONS,
    ENCODINGS,
    HEADER,
    derived_forms,
    inflections,
    lzma_filter,
    regular_forms,
)


def json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def member_bytes(data: bytes) -> int:
    # ZIP uses the same DEFLATE stream without the six-byte zlib wrapper.
    return len(zlib.compress(data, level=9)) - 6


def front_code(entries: list[str], two_ends: bool) -> list[str]:
    previous = ""
    result = []
    for word in entries:
        prefix = 0
        for first, second in zip(previous, word, strict=False):
            if first != second:
                break
            prefix += 1
        if two_ends:
            suffix = 0
            for first, second in zip(
                reversed(previous[prefix:]), reversed(word[prefix:]), strict=False
            ):
                if first != second:
                    break
                suffix += 1
            result.append(chr(prefix + 1) + chr(suffix + 1) + word[prefix : len(word) - suffix])
        else:
            result.append(chr(prefix + 1) + word[prefix:])
        previous = word
    return result


def encode_groups(
    groups: list[list[str]],
    metadata: dict,
    *,
    thorough: bool,
    word_ids: dict[str, int] | None = None,
) -> bytes:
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
    depths = (0, 1, 2) if thorough else (0, 1)
    for reverse, depth in product((False, True), depths):
        flags = int(reverse) | (2 if depth else 0) | (4 if depth == 2 else 0)
        records = []
        indexes = bytearray()
        for group in groups:
            entries = sorted(word[::-1] if reverse else word for word in group)
            records.extend(front_code(entries, depth == 2) if depth else entries)
            if word_ids is not None:
                width = metadata["index_width"]
                for entry in entries:
                    word = entry[::-1] if reverse else entry
                    indexes.extend(word_ids[word].to_bytes(width, "little"))
        text = "\0".join(records)
        tried = set()
        for index, encoding in enumerate(ENCODINGS if thorough else ENCODINGS[:1]):
            try:
                encoded = text.encode(encoding)
            except UnicodeEncodeError:
                continue
            if encoded in tried or encoded.decode(encoding) != text:
                continue
            tried.add(encoded)
            source = encoded + indexes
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
    lexicon: dict[str, list[str]], families: int, *, layout: str, blocking: str, derivations: int
) -> tuple[list[list[str]], dict, dict[str, int] | None]:
    tags = sorted({tag for values in lexicon.values() for tag in values})
    flags = {tag: 1 << i for i, tag in enumerate(tags)}
    words = {word: sum(flags[tag] for tag in values) for word, values in lexicon.items()}
    if derivations:
        claimed: dict[str, int] = defaultdict(int)
        for family, source, target, generate in DERIVATIONS:
            if not derivations & family:
                continue
            source_flag, target_flag = flags[source], flags[target]
            for word in sorted(words):
                if not words[word] & source_flag:
                    continue
                derived = generate(word)
                if words.get(derived, 0) & target_flag and not claimed[derived] & target_flag:
                    words[word] |= family << len(tags)
                    claimed[derived] |= target_flag
    if blocking != "none":
        inflected = list(inflections(words, tags, families))
        for family, root, word, mask in inflected:
            present = words.get(word, 0) & mask
            if not present or (blocking == "partial" and present != mask):
                words[root] |= family << len(tags)
    generated = regular_forms(words, tags, families)
    derived = derived_forms(words, tags)
    for word, mask in generated.items():
        words[word] = words.get(word, 0) ^ mask
    for word, mask in derived.items():
        words[word] ^= mask
    words = {word: mask for word, mask in words.items() if mask}
    if layout == "ordered":
        masks = sorted(set(words.values()))
        width = max(1, ((len(masks) - 1).bit_length() + 7) // 8)
        indices = {mask: i for i, mask in enumerate(masks)}
        return (
            [list(words)],
            {"tags": tags, "word_masks": masks, "index_width": width, "morph": families},
            {word: indices[mask] for word, mask in words.items()},
        )

    groups: dict[int, list[str]] = defaultdict(list)
    single_flags = [1 << index for index in range(len(tags) + 7)]
    for word, mask in words.items():
        if layout == "tags":
            for flag in single_flags:
                if mask & flag:
                    groups[flag].append(word)
        else:
            groups[mask].append(word)
    masks = sorted(groups)
    return (
        [groups[mask] for mask in masks],
        {"tags": tags, "masks": masks, "morph": families},
        None,
    )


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
