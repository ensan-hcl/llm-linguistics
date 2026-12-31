import bz2
import lzma
from collections import deque
from collections.abc import Collection
from itertools import product
from zlib import compressobj

from llm_linguistics.mdl import Example

from ..model.bilingual.storage import ENCODINGS, HEADER, decode_groups, lzma_filter
from ..model.fingerprints import FILTER_HEADER, fingerprint_hit, locations, table_value
from .archive import compact


def dictionary_repairs(keys: Collection[Example]) -> tuple[bytes, dict]:
    entries = {f"{lang}\t{text}" for lang, text in keys}
    if any("\0" in entry for entry in entries):
        raise ValueError("The shared dictionary encoding requires NUL-free repair keys.")
    best: tuple[int, bytes, dict] | None = None
    for reverse, suffixes in product((False, True), repeat=2):
        words = sorted(key[::-1] if reverse else key for key in entries)
        coded = front_code(words, suffixes).decode()
        flags = 2 | int(reverse) | (4 if suffixes else 0)
        for encoding, name in enumerate(ENCODINGS):
            try:
                raw = coded.encode(name)
            except UnicodeEncodeError:
                continue
            if raw.decode(name) != coded:
                continue
            variants = [
                ("bz2", [], bz2.compress(raw)),
                ("xz", [], lzma.compress(raw, preset=9)),
            ]
            for parameters in ([3, 0, 0], [3, 0, 2], [1, 0, 0]):
                variants.append(
                    (
                        "raw",
                        parameters,
                        lzma.compress(
                            raw, format=lzma.FORMAT_RAW, filters=[lzma_filter(parameters)]
                        ),
                    )
                )
            for codec, params, encoded in variants:
                header = compact(
                    {"counts": [len(entries)], "format": [codec, encoding, flags], "lzma": params}
                )
                payload = b"\2" + HEADER.pack(len(header)) + header + encoded
                size = deflated_size(payload)
                if best is None or size < best[0]:
                    best = (
                        size,
                        payload,
                        {
                            "codec": codec,
                            "encoding": name,
                            "reverse": reverse,
                            "suffixes": suffixes,
                            "parameters": params,
                            "zip_member_bytes": size,
                        },
                    )
    if best is None:
        raise ValueError("No lossless dictionary encoding covered the repair keys.")
    _, payload, metadata = best
    (recovered,), _ = decode_groups(payload[1:])
    if set(recovered) != entries:
        raise ValueError("The dictionary encoding changed the correction keys.")
    return payload, metadata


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


def filter_table(repairs: list[str], bits: int, seed: int) -> tuple[int, bytes] | None:
    block_size = max(1, (13 * len(repairs) + 29) // 30)
    size = 3 * block_size
    edges = [locations(text, block_size, bits, seed) for text in repairs]
    degree = [0] * size
    edges_at = [0] * size
    for index, (a, b, c, _) in enumerate(edges):
        for position in (a, b, c):
            degree[position] += 1
            edges_at[position] ^= index
    queue = deque(i for i, count in enumerate(degree) if count == 1)
    order = []
    while queue:
        position = queue.popleft()
        if degree[position] != 1:
            continue
        index = edges_at[position]
        order.append((position, index))
        for member in edges[index][:3]:
            degree[member] -= 1
            edges_at[member] ^= index
            if degree[member] == 1:
                queue.append(member)
    if len(order) != len(edges):
        return None

    table = bytearray((size * bits + 7) // 8)
    for position, index in reversed(order):
        a, b, c, tag = edges[index]
        value = (
            tag
            ^ table_value(table, a, bits)
            ^ table_value(table, b, bits)
            ^ table_value(table, c, bits)
        )
        offset, shift = divmod(position * bits, 8)
        table[offset] ^= (value << shift) & 255
        if shift + bits > 8:
            table[offset + 1] ^= value >> (8 - shift)
    return block_size, bytes(table)


def deflated_size(data: bytes) -> int:
    compressor = compressobj(level=9, wbits=-15)
    return len(compressor.compress(data) + compressor.flush())


def fingerprint_repairs(
    observed: Collection[Example], repairs: Collection[Example]
) -> dict[str, bytes]:
    keys = sorted(f"{lang}\t{text}" for lang, text in repairs)
    others = [f"{lang}\t{text}" for lang, text in observed if (lang, text) not in repairs]
    best = None
    for bits in (6, 8, 10, 12):
        for seed in range(16):
            fitted = filter_table(keys, bits, seed)
            if fitted is None:
                continue
            block_size, table = fitted
            vetoes = sorted(
                key for key in others if fingerprint_hit(table, key, block_size, bits, seed)
            )
            data = FILTER_HEADER.pack(block_size, bits, seed) + table
            encoded = compact(vetoes)
            size = deflated_size(data) + deflated_size(encoded)
            if best is None or size < best[0]:
                best = size, data, encoded
    if best is None:
        raise ValueError("Could not construct the guarded fingerprint corrections.")
    return {"filter.bin": best[1], "vetoes.json": best[2]}
