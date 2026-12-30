from collections import defaultdict, deque
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from functools import cache

Rule = tuple[str, ...]
LexicalIndex = dict[str, dict[str, tuple[str, ...]]]


@dataclass(frozen=True, slots=True)
class State:
    lhs: str
    rhs: Rule
    dot: int = 0
    origin: int = 0

    def next(self) -> str | None:
        return self.rhs[self.dot] if self.dot < len(self.rhs) else None

    def advance(self) -> "State":
        return State(self.lhs, self.rhs, self.dot + 1, self.origin)


@dataclass(frozen=True, slots=True)
class Derivation:
    symbol: str
    start: int
    end: int
    children: tuple["Derivation", ...] = ()


def first_characters(
    rules: Mapping[str, Sequence[Rule]], lexicon: Mapping[str, Collection[str]]
) -> dict[Rule, frozenset[str]]:
    """Compute nullable-aware FIRST sets; empty string denotes nullability."""
    first: dict[str, set[str]] = {symbol: set() for symbol in rules}
    for alternatives in rules.values():
        for rule in alternatives:
            for symbol in rule:
                if symbol not in first:
                    words = lexicon.get(symbol[1:], ()) if symbol.startswith("@") else (symbol,)
                    first[symbol] = {word[:1] for word in words}

    def sequence(rule: Rule) -> set[str]:
        result: set[str] = set()
        for symbol in rule:
            result.update(first[symbol] - {""})
            if "" not in first[symbol]:
                return result
        result.add("")
        return result

    changed = True
    while changed:
        changed = False
        for symbol, alternatives in rules.items():
            old_size = len(first[symbol])
            for rule in alternatives:
                first[symbol].update(sequence(rule))
            changed |= old_size != len(first[symbol])
    return {
        rule: frozenset(sequence(rule)) for alternatives in rules.values() for rule in alternatives
    }


def index_lexicon(lexicon: Mapping[str, Collection[str]]) -> LexicalIndex:
    index: LexicalIndex = {}
    for category, words in lexicon.items():
        starts: dict[str, list[str]] = defaultdict(list)
        for word in words:
            starts[word[:1]].append(word)
        index[category] = {first: tuple(values) for first, values in starts.items()}
    return index


def recognize(
    text: str,
    rules: Mapping[str, Sequence[Rule]],
    lexicon: Mapping[str, Collection[str]],
    root: str = "ROOT",
    first: Mapping[Rule, frozenset[str]] | None = None,
    lexical_index: LexicalIndex | None = None,
) -> bool:
    """Earley recognition over characters with latent segmentation."""
    return _recognize(text, rules, lexicon, root, first, lexical_index)


def derive(
    text: str,
    rules: Mapping[str, Sequence[Rule]],
    lexicon: Mapping[str, Collection[str]],
    root: str = "ROOT",
) -> Derivation | None:
    """Return one licensed derivation with character offsets."""
    completed: list[Derivation] = []
    _recognize(text, rules, lexicon, root, None, None, completed)
    return completed[0] if completed else None


def _recognize(
    text: str,
    rules: Mapping[str, Sequence[Rule]],
    lexicon: Mapping[str, Collection[str]],
    root: str,
    first: Mapping[Rule, frozenset[str]] | None,
    lexical_index: LexicalIndex | None,
    completed: list[Derivation] | None = None,
) -> bool:
    n = len(text)
    chart: list[set[State]] = [set() for _ in range(n + 1)]
    agenda: list[deque[State]] = [deque() for _ in range(n + 1)]
    waiting: list[dict[str, list[State]]] = [defaultdict(list) for _ in range(n + 1)]
    nullable: list[dict[str, State]] = [{} for _ in range(n + 1)]
    traces: list[dict[State, tuple[Derivation, ...]]] | None = (
        [{} for _ in range(n + 1)] if completed is not None else None
    )

    def insert(position: int, state: State, children: tuple[Derivation, ...] = ()) -> None:
        if state in chart[position]:
            return
        chart[position].add(state)
        agenda[position].append(state)
        if traces is not None:
            traces[position][state] = children
        symbol = state.next()
        if symbol is not None and symbol in rules:
            waiting[position][symbol].append(state)
        elif symbol is None and state.origin == position:
            nullable[position].setdefault(state.lhs, state)

    def advance(
        start: int, parent: State, end: int, label: str, child: State | None = None
    ) -> None:
        if traces is None:
            insert(end, parent.advance())
            return
        nested = traces[end][child] if child is not None else ()
        trace = Derivation(label, start, end, nested)
        insert(end, parent.advance(), (*traces[start][parent], trace))

    @cache
    def ends(symbol: str, position: int) -> tuple[int, ...]:
        if not symbol.startswith("@"):
            words = (symbol,)
        elif lexical_index is None:
            words = lexicon.get(symbol[1:], ())
        else:
            starts = lexical_index.get(symbol[1:], {})
            if position < n:
                words = starts.get(text[position], ()) + starts.get("", ())
            else:
                words = starts.get("", ())
        return tuple(position + len(word) for word in words if text.startswith(word, position))

    initial = State("$", (root,))
    insert(0, initial)
    for position in range(n + 1):
        while agenda[position]:
            state = agenda[position].popleft()
            symbol = state.next()
            if symbol is None:
                for parent in tuple(waiting[state.origin].get(state.lhs, ())):
                    advance(state.origin, parent, position, state.lhs, state)
            elif symbol in rules:
                for rhs in rules[symbol]:
                    if (
                        first is None
                        or "" in first[rhs]
                        or text[position : position + 1] in first[rhs]
                    ):
                        insert(position, State(symbol, rhs, origin=position))
                if nullable_child := nullable[position].get(symbol):
                    advance(position, state, position, symbol, nullable_child)
            else:
                for end in ends(symbol, position):
                    advance(position, state, end, symbol)
    final = initial.advance()
    success = final in chart[n]
    if success and traces is not None and completed is not None:
        completed.extend(traces[n][final])
    return success
