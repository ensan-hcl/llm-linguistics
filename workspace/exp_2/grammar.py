from collections import defaultdict, deque
from dataclasses import dataclass
from functools import cache

from .morphology import build_lexicon

# A chart recognizes a character-string directly; token boundaries are latent.
# Terminals are literal strings or @lexical categories.
Rule = tuple[str, ...]


@dataclass(frozen=True, slots=True)
class State:
    lhs: str
    rhs: Rule
    dot: int
    origin: int

    def next(self) -> str | None:
        return self.rhs[self.dot] if self.dot < len(self.rhs) else None

    def advance(self) -> "State":
        return State(self.lhs, self.rhs, self.dot + 1, self.origin)


class Grammar:
    def __init__(self, *, case: bool = True, polarity: bool = True):
        self.lexicon = build_lexicon()
        self.rules: dict[str, list[Rule]] = defaultdict(list)
        self.define(case=case, polarity=polarity)
        self.rules = dict(self.rules)

    def add(self, lhs: str, *rhs: str) -> None:
        self.rules[lhs].append(rhs)

    def define(self, *, case: bool, polarity: bool) -> None:
        add = self.add
        add("ROOT", "CLAUSE_plain")
        add("ROOT", "CLAUSE_polite")
        add("NP", "@N")
        add("NP", "COUNT")
        add("NP", "@DET", "NP")
        add("NP", "NP", "の", "NP")
        add("NP", "NP", "と", "NP")
        add("NP", "CLAUSE_plain", "NP")
        add("NP", "CLAUSE_plain", "の")
        add("NP", "@NA", "な", "NP")
        add("COUNT", "@NUM", "@COUNTER")

        # Common arguments, licensed particle stacks, nominal/adverbial modifiers.
        for particle in [
            "が",
            "は",
            "に",
            "で",
            "へ",
            "と",
            "から",
            "まで",
            "も",
            "には",
            "では",
            "にも",
            "にだけ",
            "だけに",
            "までに",
        ]:
            add("ARG", "NP", particle)
        for particle in ["が", "に", "で", "へ", "と", "から", "まで"]:
            add("ARG", "@WH", particle)
        add("ARG", "@ADV")
        add("ARG", "COUNT")
        add("ARG", "@NA", "に")
        add("ARG", "CLAUSE_plain", "と")
        add("ARG", "CLAUSE_plain", "か")
        add("ARG", "CLAUSE_plain", "ように")
        add("ARG", "CLAUSE_plain", "ので")
        add("ARG", "CLAUSE_plain", "から")
        add("ARG", "CLAUSE_plain", "けれど")
        add("ARG", "CLAUSE_plain", "のに")
        add("ARG", "CLAUSE_te", "から")
        add("ARG", "CLAUSE_te", "も")
        add("ARG", "CLAUSE_cond")
        add("ARG", "CLAUSE_stem", "ながら")
        add("ARG", "CLAUSE_stem", "に")
        add("NPI", "@NEG_ADV")
        add("NPI", "NP", "しか")
        for particle in ["に", "で", "へ", "から", "まで"]:
            add("NPI", "NP", particle, "しか")

        forms = ("plain", "polite", "te", "cond", "stem")
        for valency in ("I", "T"):
            for sign in ("pos", "neg"):
                args = f"ARGS_{valency}_{sign}"
                add(args)
                add(args, args, "ARG")
                if valency == "T" or not case:
                    add(args, args, "NP", "を")
                if sign == "neg" or not polarity:
                    add(args, args, "NPI")
                for form in forms:
                    if form == "stem" and sign == "neg":
                        continue
                    clause = f"CLAUSE_{form}"
                    pred = f"PRED_{valency}_{form}_{sign}"
                    verb = f"VERB_{valency}_{form}_{sign}"
                    add(clause, args, pred)
                    add(pred, verb)
                    add(verb, f"@V{valency}_{form}_{sign}")
                    add(verb, f"VERB_{valency}_te_pos", f"@AUX_{form}_{sign}")
                    add(verb, f"VERB_{valency}_stem_pos", f"@COMPOUND_{form}_{sign}")
                    if valency == "I" and form != "stem":
                        add(pred, f"@A_{form}_{sign}")
                        add(pred, "NP", f"@COP_{form}_{sign}")
                        add(pred, "@NA", f"@COP_{form}_{sign}")

    @staticmethod
    def normalize(sentence: str) -> str:
        return sentence.strip().translate(str.maketrans("", "", "。、「」！？、 \n\t"))

    def accepts(self, sentence: str) -> bool:
        text = self.normalize(sentence)
        n = len(text)
        chart: list[set[State]] = [set() for _ in range(n + 1)]
        agenda: list[deque[State]] = [deque() for _ in range(n + 1)]

        def insert(position: int, state: State) -> None:
            if state not in chart[position]:
                chart[position].add(state)
                agenda[position].append(state)

        @cache
        def ends(symbol: str, position: int) -> tuple[int, ...]:
            words = self.lexicon.get(symbol[1:], ()) if symbol.startswith("@") else (symbol,)
            return tuple(position + len(word) for word in words if text.startswith(word, position))

        root = State("$", ("ROOT",), 0, 0)
        insert(0, root)
        for position in range(n + 1):
            while agenda[position]:
                state = agenda[position].popleft()
                symbol = state.next()
                if symbol is None:
                    for waiting in tuple(chart[state.origin]):
                        if waiting.next() == state.lhs:
                            insert(position, waiting.advance())
                elif symbol in self.rules:
                    for rhs in self.rules[symbol]:
                        insert(position, State(symbol, rhs, 0, position))
                    # Nullable rules may have completed before this waiting state was inserted.
                    if any(
                        done.lhs == symbol and done.origin == position and done.next() is None
                        for done in chart[position]
                    ):
                        insert(position, state.advance())
                else:
                    for end in ends(symbol, position):
                        insert(end, state.advance())
        return root.advance() in chart[n]

    def segmentable(self, sentence: str) -> bool:
        """Lexical/morphological coverage without sequence constraints."""
        words = set().union(*self.lexicon.values())
        words.update(
            token
            for rules in self.rules.values()
            for rhs in rules
            for token in rhs
            if token not in self.rules and not token.startswith("@")
        )
        text = self.normalize(sentence)
        reachable = {0}
        for pos in range(len(text)):
            if pos in reachable:
                reachable.update(pos + len(word) for word in words if text.startswith(word, pos))
        return len(text) in reachable
