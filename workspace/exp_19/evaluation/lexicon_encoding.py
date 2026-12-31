import bz2
from collections import Counter
from io import BytesIO
from zipfile import ZipFile

from .archive import compact_json, encode_repairs, front_code, replace_member
from .reference_lexicon import HEADER, decode_groups, derived_forms, inflections, regular_forms


def indexed_words(payload: bytes) -> tuple[dict[str, int], dict]:
    (words,), metadata = decode_groups(payload)
    size = metadata["index_width"]
    indexes = metadata.pop("indexes")
    masks = metadata["word_masks"]
    return {
        word: masks[int.from_bytes(indexes[i * size : (i + 1) * size], "little")]
        for i, word in enumerate(words)
    }, metadata


def encode_indexed_words(raw: dict[str, int], metadata: dict) -> bytes:
    retained = sorted(word for word, mask in raw.items() if mask)
    counts = Counter(raw[word] for word in retained)
    masks = sorted(counts, key=lambda mask: (-counts[mask], mask))
    mask_indexes = {mask: i for i, mask in enumerate(masks)}
    size = max(1, ((len(masks) - 1).bit_length() + 7) // 8)
    header = compact_json(
        metadata
        | {
            "counts": [len(retained)],
            "format": ["bz2", 0, 2],
            "lzma": [],
            "word_masks": masks,
            "index_width": size,
        }
    )
    spellings = "\0".join(front_code(retained)).encode()
    categories = b"".join(mask_indexes[raw[word]].to_bytes(size, "little") for word in retained)
    return HEADER.pack(len(header)) + header + bz2.compress(spellings + categories)


def paradigm_encoding(payload: bytes) -> bytes:
    raw, metadata = indexed_words(payload)
    tags = metadata["tags"]
    shift = len(tags)
    tag_mask = (1 << shift) - 1
    families = metadata["morph"]
    orthography = metadata.get("orthography", 0)
    roots = raw.copy()
    for word, mask in derived_forms(raw, tags).items():
        roots[word] = roots.get(word, 0) ^ mask
    before = regular_forms(roots, tags, families, orthography)

    blockers: dict[str, int] = {}
    for family, root, target, _ in inflections(roots, tags, families, orthography):
        flag = family << shift
        observed_tags = (roots.get(target, 0) ^ before.get(target, 0)) & tag_mask
        if not observed_tags and not roots[root] & flag:
            blockers[root] = blockers.get(root, 0) | flag
    for root, flags in blockers.items():
        roots[root] |= flags
        raw[root] = raw.get(root, 0) | flags

    after = regular_forms(roots, tags, families, orthography)
    for word in before.keys() | after.keys():
        flipped = before.get(word, 0) ^ after.get(word, 0)
        if flipped:
            raw[word] = raw.get(word, 0) ^ flipped

    return encode_indexed_words(raw, metadata)


def normalize_packing(archive: bytes, package: str) -> bytes:
    lexicon = f"{package}/en.bin"
    flips = f"{package}/flips.bin"
    with ZipFile(BytesIO(archive)) as source:
        encoded = paradigm_encoding(source.read(lexicon))
        (keys,), _ = decode_groups(source.read(flips))
    archive = replace_member(archive, lexicon, encoded)
    return replace_member(archive, flips, encode_repairs(keys))
