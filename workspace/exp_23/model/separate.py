import json
from functools import cache
from pathlib import Path

from .bilingual.english import English
from .bilingual.frames import licenses_frames
from .bilingual.japanese import Japanese
from .bilingual.polarity import licenses_polarity
from .bilingual.storage import read_english
from .mandarin.grammar import structural
from .repairs import Repaired

ROOT = Path(__file__).parent


@cache
def english() -> English:
    return English(read_english(ROOT / "bilingual" / "en.bin"))


@cache
def mandarin_features() -> tuple[str, ...]:
    return tuple(json.loads((ROOT / "mandarin" / "features.json").read_bytes()))


class Separate(Repaired):
    def __init__(self, language: str) -> None:
        super().__init__(language)
        if language == "en":
            self.parser = english()
        elif language == "ja":
            self.parser = Japanese()

    def base(self, text: str) -> bool:
        if self.language == "zh":
            return structural(mandarin_features(), text)
        return licenses_frames(text) and licenses_polarity(text) and self.parser.accepts(text)
