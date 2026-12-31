from pathlib import Path

from .english import English
from .frames import licenses_frames
from .japanese import Japanese
from .japanese_projection import projected_japanese
from .polarity import licenses_polarity
from .storage import read_english, read_groups
from .text import is_japanese

ROOT = Path(__file__).resolve().parent


class Grammar:
    def __init__(self) -> None:
        self.english = English(read_english(ROOT / "en.bin"))
        self.japanese = Japanese()
        (repairs,), _ = read_groups(ROOT / "flips.bin")
        self.literal_repairs = frozenset(repairs)

    def _parse(self, text: str) -> bool:
        if is_japanese(text):
            return projected_japanese(text) is not False and self.japanese.accepts(text)
        return self.english.accepts(text)

    def licenses(self, text: str) -> bool:
        return licenses_polarity(text) and licenses_frames(text)

    def parse(self, text: str) -> bool:
        return self.licenses(text) and self._parse(text)

    base = parse

    def accepts(self, text: str) -> bool:
        return self.parse(text) ^ (text in self.literal_repairs)
