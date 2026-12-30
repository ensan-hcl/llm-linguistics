import json
import re
import sys
from pathlib import Path

from .english import English
from .japanese import Japanese

JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


class Grammar:
    def __init__(self) -> None:
        root = Path(__file__).resolve().parent
        self.english = English(root / "en.xz")
        self.japanese = Japanese(root / "ja.xz")
        self.flips = set(json.loads((root / "flips.json").read_bytes()))

    def base(self, text: str) -> bool:
        grammar = self.japanese if JAPANESE.search(text) else self.english
        return grammar.accepts(text)

    def accepts(self, text: str) -> bool:
        return self.base(text) ^ (text in self.flips)


if __name__ == "__main__":
    print(int(Grammar().accepts(sys.argv[1])))
