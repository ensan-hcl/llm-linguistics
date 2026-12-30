import json
from pathlib import Path

from .grammar import Grammar as StructuralGrammar
from .patterns import surface_features


class Grammar(StructuralGrammar):
    def __init__(self) -> None:
        super().__init__()
        rules = json.loads(Path(__file__).with_name("patterns.json").read_bytes())
        self.rules = [(tuple(feature), answer) for feature, answer in rules]

    def base(self, text: str) -> bool:
        features = surface_features(text)
        for feature, answer in self.rules:
            if feature in features:
                return answer
        return super().base(text)
