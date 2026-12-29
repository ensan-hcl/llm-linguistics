from collections.abc import Collection, Iterator, Mapping

from llm_linguistics.chart import Rule, first_characters

from .features import ArgumentFeatures, Function, Head


class FeatureRules(Mapping[str, list[Rule]]):
    """Expose reachable feature signs to the chart as it asks for predictions."""

    def __init__(self) -> None:
        self.phrases: dict[str, list[Rule]] = {}
        self.starts: dict[str, Head] = {}
        self.signs: dict[str, tuple[Head, ArgumentFeatures]] = {}
        self._names: dict[tuple[Head, ArgumentFeatures], str] = {}
        self._expanded: dict[str, list[Rule]] = {}

    def start(self, head: Head) -> str:
        floating = any(dep.function is Function.FLOATING_COUNT for dep in head.dependents)
        name = self._intern(head, ArgumentFeatures(left_edge=floating))
        self.starts[name] = head
        return name

    def _intern(self, head: Head, arguments: ArgumentFeatures) -> str:
        sign = head, arguments
        if sign not in self._names:
            name = f"VALENCE_{len(self._names)}"
            self._names[sign] = name
            self.signs[name] = sign
        return self._names[sign]

    def __contains__(self, key: object) -> bool:
        return key in self.phrases or key in self.signs

    def __iter__(self) -> Iterator[str]:
        return iter((*self.phrases, *self.signs))

    def __len__(self) -> int:
        return len(self.phrases) + len(self.signs)

    def __getitem__(self, key: str) -> list[Rule]:
        if key in self.phrases:
            return self.phrases[key]
        if key not in self._expanded:
            self._expanded[key] = self._expand(key)
        return self._expanded[key]

    def _expand(self, key: str) -> list[Rule]:
        head, arguments = self.signs[key]
        rules: list[Rule] = [()] if head.valence.saturated(arguments) else []
        rules.extend(
            (category, self._intern(head, extended))
            for category, extended in head.extensions(arguments)
        )
        return rules

    def first(self, lexicon: Mapping[str, Collection[str]]) -> "FirstCharacters":
        # Ignoring valence here gives a safe overestimate for the chart's lookahead.
        relaxed = dict(self.phrases)
        relaxed.update(
            (name, [(), *((dependent.category,) for dependent in head.dependents)])
            for name, head in self.starts.items()
        )
        return FirstCharacters(first_characters(relaxed, lexicon))


class FirstCharacters(dict[Rule, frozenset[str]]):
    def __missing__(self, rhs: Rule) -> frozenset[str]:
        # A lazy RHS is empty or starts with a constituent in the relaxed grammar.
        return self[(rhs[0],)] if rhs else frozenset({""})
