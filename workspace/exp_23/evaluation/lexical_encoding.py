import bz2
import lzma
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from ..model.bilingual.storage import (
    HEADER,
    decode_groups,
    derived_forms,
    inflections,
    lzma_filter,
    read_english,
    regular_forms,
)
from .archive import compact
from .classifier import deflated_size

ENGLISH = "bilingual/en.bin"


def indexed_entries(payload: bytes) -> tuple[dict[str, int], dict]:
    (words,), meta = decode_groups(payload)
    width = meta["index_width"]
    indexes = meta.pop("indexes")
    masks = meta["word_masks"]
    return {
        word: masks[int.from_bytes(indexes[i * width : (i + 1) * width], "little")]
        for i, word in enumerate(words)
    }, meta


def blocking_unattested_forms(entries: dict[str, int], meta: dict) -> dict[str, int]:
    """Store an inflection blocker at the stem when the projected target has no reading."""
    tags = meta["tags"]
    shift = len(tags)
    tag_mask = (1 << shift) - 1
    families = meta["morph"]
    orthography = meta.get("orthography", 0)
    roots = entries.copy()
    for word, mask in derived_forms(entries, tags).items():
        roots[word] = roots.get(word, 0) ^ mask
    projected = regular_forms(roots, tags, families, orthography)

    blockers = {}
    for family, root, target, _ in inflections(roots, tags, families, orthography):
        flag = family << shift
        if (
            not (roots.get(target, 0) ^ projected.get(target, 0)) & tag_mask
            and not roots[root] & flag
        ):
            blockers[root] = blockers.get(root, 0) | flag

    reduced = entries.copy()
    for root, flags in blockers.items():
        roots[root] |= flags
        reduced[root] = reduced.get(root, 0) | flags
    pruned = regular_forms(roots, tags, families, orthography)
    for word in projected.keys() | pruned.keys():
        correction = projected.get(word, 0) ^ pruned.get(word, 0)
        if correction:
            reduced[word] = reduced.get(word, 0) ^ correction
    return {word: mask for word, mask in reduced.items() if mask}


def front_code(spellings: list[str], suffixes: bool) -> bytes:
    records = []
    previous = ""
    for word in spellings:
        prefix = 0
        while prefix < min(len(word), len(previous)) and word[prefix] == previous[prefix]:
            prefix += 1
        suffix = 0
        if suffixes:
            while (
                suffix < min(len(word), len(previous)) - prefix
                and word[-suffix - 1] == previous[-suffix - 1]
            ):
                suffix += 1
        middle = word[prefix : len(word) - suffix]
        records.append(chr(prefix + 1) + (chr(suffix + 1) if suffixes else "") + middle)
        previous = word
    return "\0".join(records).encode()


def encodings(entries: dict[str, int], meta: dict):
    frequencies = Counter(entries.values())
    masks = sorted(frequencies, key=lambda mask: (-frequencies[mask], mask))
    indexes = {mask: i for i, mask in enumerate(masks)}
    width = max(1, ((len(masks) - 1).bit_length() + 7) // 8)
    for reverse, sort_by_class, suffixes in product((False, True), repeat=3):
        spellings = [
            (word[::-1] if reverse else word, indexes[mask]) for word, mask in entries.items()
        ]
        spellings.sort(key=lambda pair: pair[::-1] if sort_by_class else pair)
        body = front_code([word for word, _ in spellings], suffixes)
        body += b"".join(index.to_bytes(width, "little") for _, index in spellings)
        flags = 2 | int(reverse) | (4 if suffixes else 0)
        variants = [("bz2", [], bz2.compress(body)), ("xz", [], lzma.compress(body, preset=6))]
        for parameters in ([3, 0, 2], [3, 0, 0], [1, 0, 0]):
            variants.append(
                (
                    "raw",
                    parameters,
                    lzma.compress(body, format=lzma.FORMAT_RAW, filters=[lzma_filter(parameters)]),
                )
            )
        for codec, params, encoded in variants:
            header = compact(
                meta
                | {
                    "format": [codec, 0, flags],
                    "lzma": params,
                    "counts": [len(spellings)],
                    "index_width": width,
                    "word_masks": masks,
                }
            )
            yield (
                HEADER.pack(len(header)) + header + encoded,
                {
                    "reverse": reverse,
                    "sort_by_class": sort_by_class,
                    "suffixes": suffixes,
                    "codec": codec,
                    "parameters": params,
                },
            )


def optimize_lexicon(payload: bytes) -> tuple[bytes, dict]:
    raw, meta = indexed_entries(payload)
    best = (payload, {"encoding": "incumbent"})
    for label, entries in (
        ("raw_masks", raw),
        ("stem_blockers", blocking_unattested_forms(raw, meta)),
    ):
        for candidate, details in encodings(entries, meta):
            if deflated_size(candidate) < deflated_size(best[0]):
                best = candidate, {"encoding": label, **details}
    with TemporaryDirectory(prefix="exp23-lexicon-", dir="/tmp") as directory:
        old = Path(directory) / "old.bin"
        new = Path(directory) / "new.bin"
        old.write_bytes(payload)
        new.write_bytes(best[0])
        before = read_english(old)
        after = read_english(new)
        if before != after:
            raise ValueError("Lexical re-encoding changed English word forms or categories.")
        return best[0], best[1] | {
            "decoded_word_forms": len(before),
            "old_zip_member_bytes": deflated_size(payload),
            "new_zip_member_bytes": deflated_size(best[0]),
        }
