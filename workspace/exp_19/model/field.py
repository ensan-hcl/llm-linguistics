from collections import defaultdict
from collections.abc import Mapping
from typing import NamedTuple

from .signals import edit_choices, local_signal, representations, widths


class Repair(NamedTuple):
    position: int
    replacement: str
    surface_gain: int
    schematic_gain: int

    def gain(self, agreement: bool) -> int:
        if agreement:
            return 2 * min(self.surface_gain, self.schematic_gain)
        return self.surface_gain + self.schematic_gain


def alternatives(units: tuple[str, ...], language: str, weights: Mapping[str, int]) -> list[Repair]:
    candidates: dict[int, set[str]] = defaultdict(set)
    for position, replacement in edit_choices(units, language):
        candidates[position].add(replacement)
    aliases = {
        replacement: tuple(lane[0] for lane in representations((replacement,), language))
        for choices in candidates.values()
        for replacement in choices
    }
    padded = [("^", *stream, "$") for stream in representations(units, language)]
    repairs = []
    for position, choices in candidates.items():
        scores = {replacement: [0, 0] for replacement in sorted(choices)}
        center = position + 1
        for lane, stream in enumerate(padded):
            original = stream[center]
            positions = [
                (replacement, aliases[replacement][lane])
                for replacement in scores
                if aliases[replacement][lane] != original
            ]
            for width in widths(lane, language):
                if lane == 0 and len(units) <= width:
                    continue
                lower = max(0, center - width + 1)
                upper = min(center, len(stream) - width)
                for start in range(lower, upper + 1):
                    end = start + width
                    if start == 0 and end == len(stream):
                        continue
                    previous = weights.get(local_signal(language, lane, stream[start:end]), 0)
                    left, right = stream[start:center], stream[center + 1 : end]
                    for replacement, alias in positions:
                        future = weights.get(
                            local_signal(language, lane, (*left, alias, *right)), 0
                        )
                        scores[replacement][int(lane > 0)] += future - previous
        repairs.extend(
            Repair(position, replacement, *score) for replacement, score in scores.items()
        )
    return repairs


def pressure(repairs: list[Repair], toll: int, agreement: bool) -> int:
    return max(0, max((repair.gain(agreement) for repair in repairs), default=0) - toll)
