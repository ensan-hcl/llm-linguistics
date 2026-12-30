import json
import zlib
from collections.abc import Iterator
from dataclasses import dataclass

from .grammar import surface, tokens

Pattern = tuple[str, str]


@dataclass(frozen=True)
class Rule:
    value: int
    pattern: Pattern
    mask: int

    def apply(self, predictions: int) -> int:
        return predictions | self.mask if self.value else predictions & ~self.mask


def slots(mask: int) -> Iterator[int]:
    while mask:
        lowest = mask & -mask
        yield lowest.bit_length() - 1
        mask ^= lowest


def json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def description(texts: list[str], default: int, rules: list[Rule], errors: int) -> dict:
    return {
        "default": default,
        "patterns": [(rule.value, *rule.pattern) for rule in rules],
        "exceptions": [texts[i] for i in slots(errors)],
    }


def contiguous(texts: list[str], lang: str) -> dict[str, int]:
    postings: dict[str, int] = {}
    width = 4 if lang == "en" else 7
    for i, text in enumerate(texts):
        units = tokens(text, lang)
        snippets = {
            surface(units[start : start + length], lang)
            for start in range(len(units))
            for length in range(1, min(width, len(units) - start) + 1)
        }
        for snippet in snippets:
            postings[snippet] = postings.get(snippet, 0) | (1 << i)
    return {snippet: mask for snippet, mask in postings.items() if mask.bit_count() >= 3}


def ordered(
    texts: list[str], truth: int, lang: str, postings: dict[str, int]
) -> dict[Pattern, int]:
    def rank(snippet: str) -> tuple[float, str]:
        mask = postings[snippet]
        positives = (mask & truth).bit_count()
        support = mask.bit_count()
        deviation = abs(positives - support * (truth.bit_count() / len(texts)))
        return -(deviation / support**0.5), snippet

    short = [snippet for snippet in postings if len(snippet) <= (16 if lang == "en" else 4)]
    pieces = sorted(short, key=rank)[:112]
    forms = [surface(tokens(text, lang), lang) for text in texts]
    first_positions = {piece: [form.find(piece) for form in forms] for piece in pieces}
    last_positions = {piece: [form.rfind(piece) for form in forms] for piece in pieces}
    overlap = int(lang == "en")
    pairs = {}
    for first in pieces:
        if "$" in first:
            continue
        for second in pieces:
            if "^" in second:
                continue
            hits = postings[first] & postings[second]
            if hits.bit_count() < 4:
                continue
            positions = first_positions[first]
            ends = last_positions[second]
            width = len(first) - overlap
            mask = sum(1 << i for i in slots(hits) if positions[i] + width <= ends[i])
            if mask.bit_count() >= 4:
                pairs[first, second] = mask
    return pairs


def candidates(texts: list[str], truth: int, lang: str, *, pairs: bool) -> list[Rule]:
    postings = contiguous(texts, lang)
    matches = {(snippet, ""): mask for snippet, mask in sorted(postings.items())}
    if pairs:
        matches.update(ordered(texts, truth, lang, postings))
    shortest: dict[int, Pattern] = {}
    for pattern, mask in matches.items():
        previous = shortest.get(mask)
        if previous is None or (len(json_bytes(pattern)), pattern) < (
            len(json_bytes(previous)),
            previous,
        ):
            shortest[mask] = pattern
    return [
        Rule(value, pattern, mask)
        for mask, pattern in shortest.items()
        for value in (0, 1)
        if (mask & (truth if value else ~truth)).bit_count() >= 2
    ]


def induce(texts: list[str], truth: int, choices: list[Rule], default: int) -> tuple[dict, int]:
    initial = (1 << len(texts)) - 1 if default else 0
    chosen: list[Rule] = []
    prediction = initial

    def cost(rules: list[Rule], errors: int) -> int:
        data = json_bytes(description(texts, default, rules, errors))
        return len(zlib.compress(data, level=9))

    size = cost(chosen, prediction ^ truth)
    targets = [(rule, (truth if rule.value == 0 else ~truth) & rule.mask) for rule in choices]
    lengths = [len(text.encode()) for text in texts]
    length_masks = [
        sum(1 << i for i, length in enumerate(lengths) if length & (1 << column))
        for column in range(max(lengths, default=0).bit_length())
    ]

    def literal_bytes(mask: int) -> int:
        return sum((mask & column).bit_count() << i for i, column in enumerate(length_masks))

    def best_move(trials: list[Rule]) -> tuple[int, Rule, int] | None:
        best = None
        for rule in trials:
            candidate = rule.apply(prediction)
            if candidate != prediction:
                candidate_size = cost([*chosen, rule], candidate ^ truth)
                threshold = size if best is None else best[0]
                if candidate_size < threshold:
                    best = candidate_size, rule, candidate
        return best

    while True:
        errors = prediction ^ truth
        ranked = [
            ((errors & rule.mask).bit_count() - wrong.bit_count(), rule) for rule, wrong in targets
        ]
        ranked.sort(key=lambda row: (-row[0], len(row[1].pattern[0]) + len(row[1].pattern[1])))
        trials = [rule for gain, rule in ranked[:24] if gain > 0]
        best = best_move(trials)
        if best is None:
            tried = set(trials)
            ranked_by_bytes = sorted(
                (
                    (literal_bytes(errors & rule.mask) - literal_bytes(wrong), rule)
                    for rule, wrong in targets
                    if rule not in tried and (errors & rule.mask) != wrong
                ),
                key=lambda row: -row[0],
            )
            best = best_move([rule for _, rule in ranked_by_bytes[:24]])
        if best is None:
            break
        size, rule, prediction = best
        chosen.append(rule)

    for index in range(len(chosen) - 1, -1, -1):
        reduced = chosen[:index] + chosen[index + 1 :]
        candidate = initial
        for rule in reduced:
            candidate = rule.apply(candidate)
        candidate_size = cost(reduced, candidate ^ truth)
        if candidate_size <= size:
            chosen, prediction, size = reduced, candidate, candidate_size
    return description(texts, default, chosen, prediction ^ truth), size
