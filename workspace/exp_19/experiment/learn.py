from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import product
from math import exp
from random import Random

from ..model.field import alternatives
from ..model.signals import signals, surface_units


@dataclass(frozen=True)
class Settings:
    capacity: int
    contrast: float = 0.75
    support: int = 4
    step: float = 0.5
    abstract: bool = False


def contrast_edges(
    units: Sequence[tuple[str, ...]], labels: Sequence[bool]
) -> list[tuple[int, int]]:
    exact: dict[tuple[str, ...], list[int]] = defaultdict(list)
    neighbors: dict[tuple[int, tuple[str, ...]], list[int]] = defaultdict(list)
    edges: set[tuple[int, int]] = set()

    def link(i: int, j: int) -> None:
        if labels[i] != labels[j]:
            edges.add((i, j) if labels[i] else (j, i))

    for i, row in enumerate(units):
        exact[row].append(i)
    for i, row in enumerate(units):
        if len(row) < 4:
            continue
        for offset in range(len(row)):
            residual = row[:offset] + row[offset + 1 :]
            for j in exact.get(residual, ()):
                link(i, j)
            group = neighbors[offset, residual]
            for j in group:
                if units[j][offset] != row[offset]:
                    link(i, j)
            group.append(i)
    counts: Counter[int] = Counter()
    retained = []
    for good, bad in sorted(edges):
        if counts[good] < 8 and counts[bad] < 8:
            retained.append((good, bad))
            counts.update((good, bad))
    return retained


def select_signals(
    features: list[set[str]], labels: list[bool], edges: list[tuple[int, int]], settings: Settings
) -> list[str]:
    support = Counter(signal for row in features for signal in row)
    positives = Counter(
        signal for row, label in zip(features, labels, strict=True) if label for signal in row
    )
    disagreement: Counter[str] = Counter()
    for good, bad in edges:
        disagreement.update(features[good] - features[bad])
        disagreement.subtract(features[bad] - features[good])
    prior = sum(labels) / len(labels)
    available = [
        signal
        for signal, count in support.items()
        if count >= settings.support and (not settings.abstract or signal[2:4] != "0:")
    ]
    available.sort(
        key=lambda signal: (
            -abs(
                positives[signal]
                - support[signal] * prior
                + settings.contrast * disagreement[signal]
            )
            / (support[signal] + 5) ** 0.5,
            signal,
        )
    )
    return available[: settings.capacity]


def coefficient_update(
    postings: list[int],
    margins: list[float],
    importance: list[float],
    weight: float,
    regularizer: float,
) -> float:
    slope = weight * regularizer
    curvature = regularizer
    for posting in postings:
        index = abs(posting) - 1
        direction = 1 if posting > 0 else -1
        missing = 1 / (1 + exp(max(-60.0, min(60.0, margins[index]))))
        scaled = importance[index] * missing
        slope -= direction * scaled
        curvature += scaled * (1 - missing)
    delta = max(-1.0, min(1.0, -slope / curvature))
    for posting in postings:
        if posting > 0:
            margins[posting - 1] += delta
        else:
            margins[-posting - 1] -= delta
    return weight + delta


def fit_field(data: list[tuple[str, bool]], language: str, settings: Settings) -> dict:
    units = [surface_units(text, language) for text, _ in data]
    labels = [label for _, label in data]
    features = [signals(row, language) for row in units]
    edges = contrast_edges(units, labels) if settings.contrast else []
    selected = select_signals(features, labels, edges, settings)
    indices = {name: index for index, name in enumerate(selected)}
    compact = [{indices[signal] for signal in row if signal in indices} for row in features]
    postings: list[list[int]] = [[] for _ in indices]
    instances = [index + 1 if label else -(index + 1) for index, label in enumerate(labels)]
    for posting, row in zip(instances, compact, strict=True):
        for key in row:
            postings[key].append(posting)
    for index, (good, bad) in enumerate(edges, len(labels) + 1):
        for key in compact[good] - compact[bad]:
            postings[key].append(index)
        for key in compact[bad] - compact[good]:
            postings[key].append(-index)
    importance = [1.0] * len(labels) + [settings.contrast] * len(edges)
    margins = [0.0] * len(importance)
    weights = [0.0] * len(selected)
    intercept = 0.0
    schedule = list(range(len(selected)))
    random = Random(19)
    for _ in range(12):
        intercept = coefficient_update(instances, margins, importance, intercept, 0.01)
        random.shuffle(schedule)
        for key in schedule:
            weights[key] = coefficient_update(postings[key], margins, importance, weights[key], 1.5)

    quantized = {
        key: coefficient
        for key, weight in zip(selected, weights, strict=True)
        if (coefficient := round(weight / settings.step))
    }
    support = [4 * sum(quantized.get(signal, 0) for signal in row) for row in features]
    gains = []
    for row in units:
        repairs = alternatives(row, language, quantized)
        gains.append(
            tuple(
                max((repair.gain(both) for repair in repairs), default=0) for both in (False, True)
            )
        )
    center = -round(4 * intercept / settings.step)
    absolute, absolute_errors = boundary(support, labels, center)
    candidates = []
    for agreement, inhibition, toll in product((False, True), (1, 2, 3, 4, 6), (0, 1, 2, 4, 6, 8)):
        scores = [
            value - inhibition * max(0, gain[int(agreement)] - toll)
            for value, gain in zip(support, gains, strict=True)
        ]
        threshold, errors = boundary(scores, labels, center)
        candidates.append(
            (errors, abs(threshold - center), inhibition, toll, not agreement, threshold)
        )
    _, _, inhibition, toll, disagreement, threshold = min(candidates)
    stability_threshold, _ = boundary(
        [-max(0, gain[int(not disagreement)] - toll) for gain in gains], labels, 0
    )
    return {
        "weights": quantized,
        "agreement": not disagreement,
        "inhibition": inhibition,
        "toll": toll,
        "threshold": threshold,
        "absolute_threshold": absolute,
        "stability_threshold": stability_threshold,
        "training_pairs": len(edges),
        "absolute_training_errors": absolute_errors,
    }


def boundary(scores: list[int], labels: list[bool], center: int) -> tuple[int, int]:
    data: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for value, label in zip(scores, labels, strict=True):
        data[value][label] += 1
    errors = len(labels) - sum(labels)
    candidates = []
    for score, (negative, positive) in sorted(data.items()):
        candidates.append((errors, abs(score - center), score))
        errors += positive - negative
    score = max(data) + 1
    candidates.append((errors, abs(score - center), score))
    errors, _, threshold = min(candidates)
    return threshold, errors
