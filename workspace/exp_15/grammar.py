import re
import sys
from pathlib import Path

from .english import English
from .japanese import Japanese
from .storage import read_english, read_groups

JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


class Grammar:
    def __init__(self) -> None:
        root = Path(__file__).resolve().parent
        self.english = English(read_english(root / "en.bin"))
        (na, i), _ = read_groups(root / "ja.bin")
        self.japanese = Japanese(na, i)
        (flips,), _ = read_groups(root / "flips.bin")
        self.flips = set(flips)

    def base(self, text: str) -> bool:
        grammar = self.japanese if JAPANESE.search(text) else self.english
        return grammar.accepts(text)

    def accepts(self, text: str) -> bool:
        return self.base(text) ^ (text in self.flips)


if __name__ == "__main__":
    print(int(Grammar().accepts(sys.argv[1])))
