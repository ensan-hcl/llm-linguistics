import bz2
import json
from pathlib import Path

from .field import alternatives, pressure
from .repair_codec import read_groups
from .signals import language_of, signals, surface_units

ROOT = Path(__file__).resolve().parent


class Grammar:
    def __init__(self, mode: str = "full") -> None:
        self.mode = mode
        self.field = json.loads(bz2.decompress((ROOT / "field.bz2").read_bytes()))
        (repairs,), _ = read_groups(ROOT / "flips.bin")
        self.repairs = frozenset(repairs)

    def inspect(self, text: str) -> dict:
        language = language_of(text)
        units = surface_units(text, language)
        model = self.field[language]
        weights = model["weights"]
        support = sum(weights.get(signal, 0) for signal in signals(units, language))
        repairs = alternatives(units, language, weights)
        agreement = model["agreement"]
        best = max(repairs, key=lambda repair: repair.gain(agreement), default=None)
        strain = pressure(repairs, model["toll"], agreement)
        score = 4 * support - model["inhibition"] * strain
        return {
            "language": language,
            "units": units,
            "support": support,
            "best_edit": None if best is None else best._asdict(),
            "pressure": strain,
            "score": score,
            "threshold": model["threshold"],
            "structural": score >= model["threshold"],
            "literal_repair": text in self.repairs,
            "prediction": self.accepts(text),
        }

    def parse(self, text: str) -> bool:
        language = language_of(text)
        units = surface_units(text, language)
        model = self.field[language]
        weights = model["weights"]
        if self.mode == "stability":
            repairs = alternatives(units, language, weights)
            return (
                -pressure(repairs, model["toll"], model["agreement"])
                >= model["stability_threshold"]
            )
        score = 4 * sum(weights.get(signal, 0) for signal in signals(units, language))
        if self.mode == "absolute":
            return score >= model["absolute_threshold"]
        if model["inhibition"]:
            repairs = alternatives(units, language, weights)
            score -= model["inhibition"] * pressure(repairs, model["toll"], model["agreement"])
        return score >= model["threshold"]

    def accepts(self, text: str) -> bool:
        return self.parse(text) ^ (text in self.repairs)
