from llm_linguistics.chart import first_characters, index_lexicon, recognize

from .lexicon.inventory import lexical_entries
from .syntax import compile_syntax

IGNORED = str.maketrans("", "", "。、「」！？ \n\t")


def normalize(sentence: str) -> str:
    return sentence.strip().translate(IGNORED)


class Grammar:
    def __init__(self) -> None:
        self.rules = compile_syntax()
        symbols = {symbol for rules in self.rules.values() for rhs in rules for symbol in rhs}
        categories = {symbol[1:] for symbol in symbols if symbol.startswith("@")}
        self.lexicon = {key: words for key, words in lexical_entries().items() if key in categories}
        self.first = first_characters(self.rules, self.lexicon)
        self.lexical_index = index_lexicon(self.lexicon)
        words = {symbol for symbol in symbols - self.rules.keys() if not symbol.startswith("@")}
        words.update(word for entries in self.lexicon.values() for word in entries)
        self.surface_index = index_lexicon({"words": words})["words"]

    def accepts(self, sentence: str) -> bool:
        candidates = [normalize(sentence)]
        if "、" in sentence:
            candidates.append("、".join(normalize(part) for part in sentence.split("、")))
        return any(
            recognize(
                candidate,
                self.rules,
                self.lexicon,
                first=self.first,
                lexical_index=self.lexical_index,
            )
            for candidate in candidates
        )

    def segmentable(self, sentence: str) -> bool:
        text = normalize(sentence)
        ends = {0}
        for position, initial in enumerate(text):
            if position in ends:
                ends.update(
                    position + len(word)
                    for word in self.surface_index.get(initial, ())
                    if text.startswith(word, position)
                )
        return len(text) in ends
