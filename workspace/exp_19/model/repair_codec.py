import bz2
import json
import lzma
from pathlib import Path
from struct import Struct

HEADER = Struct(">I")
ENCODINGS = ("utf-8", "utf-16-le", "gb18030", "shift_jis_2004")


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
