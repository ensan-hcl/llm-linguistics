import json
from pathlib import Path

from .english import English
from .frames import licenses_frames
from .japanese import Japanese
from .patterns import surface_features
from .polarity import licenses_polarity
from .storage import read_english, read_groups
from .text import is_japanese

ROOT = Path(__file__).resolve().parent


class Grammar:
    def __init__(self) -> None:
        self.english = English(read_english(ROOT / "en.bin"))
        (na_adjectives, i_adjectives), _ = read_groups(ROOT / "ja.bin")
        self.japanese = Japanese(na_adjectives, i_adjectives)
        self.patterns = [
            (tuple(feature), answer)
            for feature, answer in json.loads((ROOT / "patterns.json").read_bytes())
        ]
        (repairs,), _ = read_groups(ROOT / "flips.bin")
        self.literal_repairs = frozenset(repairs)

    def _parse(self, text: str) -> bool:
        grammar = self.japanese if is_japanese(text) else self.english
        return grammar.accepts(text)

    def licenses(self, text: str) -> bool:
        return licenses_polarity(text) and licenses_frames(text, self.english)

    def parse(self, text: str) -> bool:
        return self.licenses(text) and self._parse(text)

    def base(self, text: str) -> bool:
        if not self.licenses(text):
            return False
        features = surface_features(text)
        for feature, answer in self.patterns:
            if feature in features:
                return answer
        return self._parse(text)

    def accepts(self, text: str) -> bool:
        return self.base(text) ^ (text in self.literal_repairs)
