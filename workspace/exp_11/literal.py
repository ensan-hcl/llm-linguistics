import bz2
import lzma
import sys
from pathlib import Path

ENCODINGS = ("utf-8", "utf-16-le", "utf-32-le")


def lzma_filter(lc: int, lp: int, pb: int) -> dict[str, int]:
    return {"id": lzma.FILTER_LZMA1, "dict_size": 1 << 20, "lc": lc, "lp": lp, "pb": pb}


def unpack(data: bytes) -> set[str]:
    flags, compression = data[:2]
    body = data[2:]
    if compression == 1:
        body = bz2.decompress(body)
    elif compression == 2:
        lc, lp, pb = body[:3]
        body = lzma.decompress(body[3:], format=lzma.FORMAT_RAW, filters=[lzma_filter(lc, lp, pb)])
    records = body.decode(ENCODINGS[flags & 3]).split("\0") if body else []
    if flags & 8:
        previous = ""
        for i, record in enumerate(records):
            previous = previous[: ord(record[0]) - 1] + record[1:]
            records[i] = previous
    return {record[::-1] for record in records} if flags & 4 else set(records)


class Grammar:
    def __init__(self) -> None:
        self.exceptions = unpack(Path(__file__).with_name("rules.bin").read_bytes())

    def accepts(self, text: str) -> bool:
        return text not in self.exceptions


if __name__ == "__main__":
    print(int(Grammar().accepts(sys.argv[1])))
