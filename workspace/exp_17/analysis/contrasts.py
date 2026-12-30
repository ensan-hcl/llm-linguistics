from collections import defaultdict
from itertools import combinations
from typing import NamedTuple
from unicodedata import normalize

from llm_linguistics.data import read_json
from llm_linguistics.mdl import predict

from ..evaluation.archive import pack_model
from ..evaluation.replay import REFERENCE, reference_archive, structural_archive, without_repairs
from ..experiment.observations import Counts, through_exp16
from ..model.english import tokens_for
from ..model.text import is_japanese


class Contrast(NamedTuple):
    language: str
    accepted: str
    rejected: str
    edit: tuple[str, str]


def units(text: str, language: str) -> tuple[str, ...]:
    if language == "ja":
        return tuple("".join(normalize("NFKC", text).split()).strip("。!?"))
    return tuple(word.lower() for word in tokens_for(text, keep_contraction=True))


def minimal_contrasts(counts: Counts) -> list[Contrast]:
    sequences: dict[tuple[str, tuple[str, ...]], list[str]] = defaultdict(list)
    contexts: dict[tuple[str, int, tuple[str, ...]], list[tuple[str, str]]] = defaultdict(list)
    judgments: dict[str, bool] = {}
    for text, votes in counts.items():
        if len(votes) != 1:
            continue
        judgments[text] = next(iter(votes))
        language = "ja" if is_japanese(text) else "en"
        sequence = units(text, language)
        sequences[language, sequence].append(text)
        for index, unit in enumerate(sequence):
            rest = sequence[:index] + sequence[index + 1 :]
            contexts[language, index, rest].append((unit, text))

    contrasts: dict[tuple[str, str], Contrast] = {}
    for (language, _, rest), entries in contexts.items():
        shorter = [("∅", text) for text in sequences.get((language, rest), ())]
        for (first, left), (second, right) in combinations(entries + shorter, 2):
            if first == second or judgments[left] == judgments[right]:
                continue
            if judgments[right]:
                first, second = second, first
                left, right = right, left
            contrasts[left, right] = Contrast(language, left, right, (first, second))
    return list(contrasts.values())


def summarize(outcomes: list[tuple[bool, bool]]) -> dict[str, int]:
    return {
        "pairs": len(outcomes),
        "reference": sum(before for before, _ in outcomes),
        "candidate": sum(after for _, after in outcomes),
        "fixed": outcomes.count((False, True)),
        "introduced": outcomes.count((True, False)),
    }


def compare_contrasts() -> dict:
    history = through_exp16()
    contrasts = minimal_contrasts(history.counts)
    corpus = [
        ("text", text)
        for text in dict.fromkeys(
            sentence for item in contrasts for sentence in (item.accepted, item.rejected)
        )
    ]
    final = read_json(REFERENCE / "final" / "frozen.json")
    if history.digest != final["training_sha256"]:
        raise ValueError("The contrast corpus does not match the exp16 checkpoint.")
    archives = without_repairs(reference_archive(final["model"]), pack_model())
    texts = [text for _, text in corpus]
    before, after = [
        dict(zip(texts, predict(structural_archive(archive), corpus), strict=True))
        for archive in archives
    ]

    languages: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    edits: dict[tuple[str, tuple[str, str]], list[tuple[bool, bool]]] = defaultdict(list)
    for language, accepted, rejected, edit in contrasts:
        result = (
            before[accepted] and not before[rejected],
            after[accepted] and not after[rejected],
        )
        languages[language].append(result)
        edits[language, edit].append(result)

    ranked = sorted(edits, key=lambda group: (-len(edits[group]), group))
    return {
        "corpus_sha256": history.digest,
        "layer": "structural",
        "languages": {language: summarize(outcomes) for language, outcomes in languages.items()},
        "edits": [
            {"language": language, "edit": edit, **summarize(edits[language, edit])}
            for language, edit in ranked
        ],
    }
