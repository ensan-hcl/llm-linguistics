from functools import cache
from pathlib import Path

from .features import features

ROOT = Path(__file__).parent
LANGUAGES = ("en", "ja", "zh")


@cache
def weights() -> bytes:
    return (ROOT / "weights.bin").read_bytes()


class Linear:
    def __init__(self, language: str) -> None:
        self.language = language
        self.width = len(weights()) // len(LANGUAGES)
        start = LANGUAGES.index(language) * self.width
        self.weights = weights()[start : start + self.width]

    def base(self, text: str) -> bool:
        return sum(self.weights[i] - 128 for i in features(text, self.language, self.width)) >= 0
