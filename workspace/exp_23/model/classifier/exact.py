from ..repairs import Repaired
from .linear import Linear


class ExactClassifier(Linear, Repaired):
    def __init__(self, language: str) -> None:
        Linear.__init__(self, language)
        Repaired.__init__(self, language)
