import json
import lzma
from functools import cache
from pathlib import Path


@cache
def corrections(path: Path) -> frozenset[str]:
    if not path.exists():
        return frozenset()
    data = path.read_bytes()
    if data[0] == 2:
        from .bilingual.storage import decode_groups

        (keys,), _ = decode_groups(data[1:])
        return frozenset(keys)
    rows = json.loads(lzma.decompress(data[1:]) if data[0] else data[1:])
    if not data[0]:
        return frozenset(rows)
    keys = set()
    previous = ""
    for common, suffix in rows:
        previous = previous[:common] + suffix
        keys.add(previous)
    return frozenset(keys)


class Repaired:
    def __init__(self, language: str) -> None:
        self.language = language
        directory = Path(__file__).parent
        filtered = directory / "filter.bin"
        if filtered.exists():
            from .filter_repair import guarded_lookup

            self.flips = guarded_lookup(filtered)
        else:
            self.flips = corrections(directory / "repairs.bin").__contains__

    def base(self, text: str) -> bool:
        raise NotImplementedError

    def accepts(self, text: str) -> bool:
        return self.base(text) ^ self.flips(f"{self.language}\t{text}")
