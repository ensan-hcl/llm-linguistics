import bz2
import lzma
from collections.abc import Collection
from itertools import product

from llm_linguistics.mdl import Example

from ..model.bilingual.storage import ENCODINGS, HEADER, decode_groups, lzma_filter
from .archive import compact
from .classifier import deflated_size
from .lexical_encoding import front_code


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
