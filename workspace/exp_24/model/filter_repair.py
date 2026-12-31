import json
from collections.abc import Callable
from functools import cache
from pathlib import Path

from .fingerprints import FILTER_HEADER, fingerprint_hit


@cache
def guarded_lookup(path: Path) -> Callable[[str], bool]:
    data = path.read_bytes()
    block_size, bits, seed = FILTER_HEADER.unpack_from(data)
    table = data[FILTER_HEADER.size :]
    vetoes = frozenset(json.loads(path.with_name("vetoes.json").read_bytes()))

    def matches(key: str) -> bool:
        return key not in vetoes and fingerprint_hit(table, key, block_size, bits, seed)

    return matches
