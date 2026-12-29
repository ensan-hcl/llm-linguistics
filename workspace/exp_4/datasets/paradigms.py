from collections import defaultdict
from os.path import commonprefix

from ..grammar import Grammar

Endings = tuple[tuple[str, tuple[str, ...]], ...]


class InflectionParadigms:
    def __init__(self) -> None:
        self.endings: dict[Endings, int] = {}
        self.stems: dict[tuple[str, int], set[str]] = defaultdict(set)

    def add(self, role: str, forms: dict[str, set[str]]) -> bool:
        stem = commonprefix([word for words in forms.values() for word in words])
        if not stem:
            return False
        endings = tuple(
            (form, tuple(sorted(word[len(stem) :] for word in words)))
            for form, words in sorted(forms.items())
        )
        index = self.endings.setdefault(endings, len(self.endings))
        self.stems[role, index].add(stem)
        return True

    def install(self, grammar: Grammar) -> None:
        endings_by_index = {index: endings for endings, index in self.endings.items()}
        for (role, index), stems in self.stems.items():
            stem = f"PARADIGM_STEM_{role}_{index}"
            grammar.lexicon[stem] = stems
            for form, endings in endings_by_index[index]:
                verb = f"VERB_{role}_{form}"
                if verb not in grammar.rules:
                    continue
                if "" in endings:
                    grammar.add(verb, f"@{stem}")
                nonempty = set(endings) - {""}
                if nonempty:
                    ending = f"PARADIGM_ENDING_{index}_{form}"
                    grammar.lexicon[ending] = nonempty
                    grammar.add(verb, f"@{stem}", f"@{ending}")

    def size(self) -> int:
        return sum(map(len, self.stems.values())) + sum(
            sum(bool(ending) for ending in words)
            for endings in self.endings
            for _, words in endings
        )
