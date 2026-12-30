from collections import defaultdict
from itertools import pairwise

from llm_linguistics.chart import recognize

from .english_lexicon import MASS, closed_classes, vowel_onset
from .english_rules import build_rules
from .text import ENGLISH_TOKEN

NEGATIVE_AUXILIARIES = {"ca": "can", "wo": "will", "sha": "shall"}
FINITE_AUXILIARIES = {
    "am",
    "is",
    "are",
    "was",
    "were",
    "do",
    "does",
    "did",
    "can",
    "could",
    "will",
    "would",
    "should",
    "may",
    "might",
    "must",
}
NEGATIVE_LICENSORS = {"not", "never", "hardly", "scarcely", "fail", "failed"}
QUANTIFIER_LICENSORS = {"no", "nobody", "nothing", "neither", "only"}
DEMONSTRATIVE_NUMBER = {"this": "N_SG", "that": "N_SG", "these": "N_PL", "those": "N_PL"}


def tokens_for(sentence: str) -> list[str]:
    normalized = sentence.strip().rstrip(".?!").replace("’", "'")
    tokens = []
    for token in ENGLISH_TOKEN.findall(normalized):
        word = token.lower()
        if word.endswith("n't"):
            stem = word[:-3]
            tokens.extend((NEGATIVE_AUXILIARIES.get(stem, stem), "not"))
        else:
            tokens.append(token)
    return tokens


def licenses_ever(tokens: list[str], *, question: bool) -> bool:
    if question:
        return True
    words = [token.lower() for token in tokens]
    finite = 0
    for index, word in enumerate(words):
        if word in FINITE_AUXILIARIES:
            finite = index
        if word == "ever" and not (
            NEGATIVE_LICENSORS.intersection(words[finite:index])
            or QUANTIFIER_LICENSORS.intersection(words[: min(4, index)])
        ):
            return False
    return True


def articles_agree(tokens: list[str]) -> bool:
    for article, following in pairwise(tokens):
        if article.lower() in {"a", "an"}:
            onset = vowel_onset(following)
            if onset is not None and onset != (article.lower() == "an"):
                return False
    return True


class English:
    def __init__(self, lexicon: dict[str, list[str]]) -> None:
        self.open_words = lexicon
        self.closed_words = closed_classes()
        self.rules = build_rules()

    def categories(self, token: str, position: int) -> set[str]:
        word = token.lower()
        if word in self.closed_words:
            tags = self.closed_words[word]
            if word in {"have", "has", "had", "do", "does", "did", "like"}:
                return tags | set(self.open_words.get(word, ()))
            return tags | ({"N_SG"} if {"TIME_UNIT", "BARE_PLACE", "TRANSPORT"} & tags else set())
        if token.isdecimal():
            return {"DET_SG"} if int(token) == 1 else {"DET_PL", "CARD_PL"}
        if not word[0].isalpha():
            return set()
        tags = set(self.open_words.get(word, ()))
        if word in MASS:
            tags.add("N_MASS")
        if token[0].isupper() and (position or not tags):
            tags.add("NAME")
        if not tags:
            tags.add("N_PL" if word.endswith("s") else "N_SG")
            if word.endswith("ly"):
                tags.add("ADVERB")
            elif word.endswith(("ous", "ful", "less", "able", "ive", "ic")):
                tags.add("ADJ")
        return tags

    def demonstratives_agree(self, tokens: list[str], labels: list[set[str]]) -> bool:
        for index, token in enumerate(tokens[:-2]):
            number = DEMONSTRATIVE_NUMBER.get(token.lower())
            if not number:
                continue
            head = index + 1
            while head < len(labels) and "ADJ" in labels[head]:
                head += 1
            if (
                index + 1 < head < len(labels)
                and {"N_SG", "N_PL"} & labels[head]
                and number not in labels[head]
            ):
                return False
        return True

    def accepts(self, sentence: str) -> bool:
        tokens = tokens_for(sentence)
        if not licenses_ever(tokens, question=sentence.rstrip().endswith("?")):
            return False
        labels = [self.categories(token, index) for index, token in enumerate(tokens)]
        if not (self.demonstratives_agree(tokens, labels) and articles_agree(tokens)):
            return False
        lexicon: dict[str, set[str]] = defaultdict(set)
        symbols = [f"{index} " for index in range(len(tokens))]
        for symbol, categories in zip(symbols, labels, strict=True):
            if {"ADJ", "V_PAST"} <= categories and "V_PART" not in categories:
                categories = (categories - {"ADJ"}) | {"STATE_ADJ"}
            for category in categories:
                lexicon[category].add(symbol)
        return recognize("".join(symbols), self.rules, lexicon)
