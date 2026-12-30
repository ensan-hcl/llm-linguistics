from pathlib import Path

from llm_linguistics.data import read_json

from .japanese.inventory import verb_projections
from .japanese.morphology import adjective_forms, inflect

DIRECTORY = Path(__file__).with_name("vocabulary_data")


def expand_lexicon(language: str, lexicon: dict[str, set[str]]) -> None:
    data = read_json(DIRECTORY / f"{language}.json")

    def add(category: str, words: list[str] | set[str]) -> None:
        lexicon.setdefault(category, set()).update(words)

    for category, words in data["surfaces"].items():
        add(category, words)
    for lemma, kind, frames in data.get("verbs", ()):
        conjugation = inflect(lemma, kind)
        for frame in frames:
            for prefix, forms in verb_projections(frame, conjugation):
                for category, words in forms.items():
                    add(f"{prefix}_{category}", words)
    for lemma in data.get("adjectives", ()):
        for category, words in adjective_forms(lemma).items():
            add(f"A_{category}", words)
        add("ADV", {lemma[:-1] + "く"})
        add("NA", {lemma[:-1] + "そう"})
