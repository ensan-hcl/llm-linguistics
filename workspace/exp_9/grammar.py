import re
from collections.abc import Iterator
from functools import cache
from typing import Literal

from llm_linguistics.chart import Rule, first_characters, index_lexicon, recognize

from .english.syntax import compile_english
from .japanese.inventory import lexical_entries
from .japanese.syntax import compile_syntax
from .vocabulary import expand_lexicon

Language = Literal["en", "ja"]
Vocabulary = Literal["closed", "expanded"]
JAPANESE_IGNORED = str.maketrans("", "", "。、「」！？ \n\t")


def english_tokens(sentence: str) -> list[str]:
    text = sentence.strip().lower().replace("’", "'").replace(",", " , ").rstrip(".?!")
    text = re.sub(r"(?<=[a-z])('s|(?<=s)')(?= |$)", r" \1", text)
    return re.sub(r'[.!?](?=")', "", text).replace('"', ' " ').split()


class Grammar:
    def __init__(self, language: Language, vocabulary: Vocabulary = "expanded") -> None:
        self.language = language
        rules: dict[str, list[Rule]]
        if language == "en":
            rules, lexicon = compile_english()
        elif language == "ja":
            rules, lexicon = compile_syntax(), lexical_entries()
        else:
            raise ValueError(f"Unsupported language: {language}")
        if vocabulary == "expanded":
            expand_lexicon(language, lexicon)
        elif vocabulary != "closed":
            raise ValueError(f"Unsupported vocabulary: {vocabulary}")

        symbols = {
            symbol for alternatives in rules.values() for rhs in alternatives for symbol in rhs
        }
        separator = " " if language == "en" else ""
        terminals = {symbol for symbol in symbols - rules.keys() if not symbol.startswith("@")}
        if language == "ja":
            categories = {symbol[1:] for symbol in symbols if symbol.startswith("@")}
            lexicon = {key: words for key, words in lexicon.items() if key in categories}
        self.rules = {
            head: [
                tuple(part + separator if part in terminals else part for part in rhs)
                for rhs in body
            ]
            for head, body in rules.items()
        }
        self.lexicon = {
            name: {word + separator for word in words} for name, words in lexicon.items()
        }
        self.first = first_characters(self.rules, self.lexicon)
        self.index = index_lexicon(self.lexicon)
        surfaces = {word + separator for word in terminals}.union(*self.lexicon.values())
        self.surface_index = index_lexicon({"words": surfaces})["words"]

    def _forms(self, sentence: str) -> Iterator[str]:
        if self.language == "en":
            yield "".join(word + " " for word in english_tokens(sentence))
        else:
            yield sentence.strip().translate(JAPANESE_IGNORED)
            if "、" in sentence:
                yield "、".join(
                    part.strip().translate(JAPANESE_IGNORED) for part in sentence.split("、")
                )

    def accepts(self, sentence: str) -> bool:
        return any(
            recognize(text, self.rules, self.lexicon, first=self.first, lexical_index=self.index)
            for text in self._forms(sentence)
            if self._segmentable(text)
        )

    def segmentable(self, sentence: str) -> bool:
        return self._segmentable(next(self._forms(sentence)))

    def _segmentable(self, text: str) -> bool:
        ends = {0}
        for position, initial in enumerate(text):
            if position in ends:
                ends.update(
                    position + len(word)
                    for word in self.surface_index.get(initial, ())
                    if text.startswith(word, position)
                )
        return len(text) in ends


@cache
def grammar(language: Language) -> Grammar:
    return Grammar(language)
