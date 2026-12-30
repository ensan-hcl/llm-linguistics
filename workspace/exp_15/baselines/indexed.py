import sys
from hashlib import blake2b
from pathlib import Path
from struct import Struct, iter_unpack

HEADER = Struct("<HBH")


def mask(text: str, width: int, degree: int, seed: int) -> int:
    digest = blake2b(text.encode(), digest_size=2 * degree, person=seed.to_bytes(2, "little"))
    positions = 0
    for (index,) in iter_unpack("<H", digest.digest()):
        positions ^= 1 << (index % width)
    return positions


class Grammar:
    def __init__(self) -> None:
        data = Path(__file__).with_name("rules.bin").read_bytes()
        self.width, self.degree, self.seed = HEADER.unpack_from(data)
        self.table = int.from_bytes(data[HEADER.size :], "little")

    def accepts(self, text: str) -> bool:
        row = mask(text, self.width, self.degree, self.seed)
        return (row & self.table).bit_count() % 2 == 0


if __name__ == "__main__":
    print(int(Grammar().accepts(sys.argv[1])))
