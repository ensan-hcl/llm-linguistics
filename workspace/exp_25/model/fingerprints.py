from hashlib import blake2b
from struct import Struct

FILTER_HEADER = Struct("<HBB")
HASH_WORDS = Struct("<4Q")


def locations(text: str, block_size: int, bits: int, seed: int) -> tuple[int, int, int, int]:
    digest = blake2b(
        text.encode(), digest_size=HASH_WORDS.size, person=seed.to_bytes(1, "little")
    ).digest()
    first, second, third, tag = HASH_WORDS.unpack(digest)
    return (
        first % block_size,
        block_size + second % block_size,
        2 * block_size + third % block_size,
        tag & ((1 << bits) - 1),
    )


def table_value(table: bytes | bytearray, position: int, bits: int) -> int:
    offset, shift = divmod(position * bits, 8)
    word = int.from_bytes(table[offset : offset + 3], "little")
    return (word >> shift) & ((1 << bits) - 1)


def fingerprint_hit(table: bytes, text: str, block_size: int, bits: int, seed: int) -> bool:
    a, b, c, tag = locations(text, block_size, bits, seed)
    return (
        table_value(table, a, bits) ^ table_value(table, b, bits) ^ table_value(table, c, bits)
        == tag
    )
