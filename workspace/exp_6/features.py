from dataclasses import dataclass
from enum import Enum, auto

DEFAULT_ADJUNCTS = frozenset(
    ("ARG", "DAT_TIME", "INST", "LOC", "LINK_TE", "LINK_NONVERBAL", "DAT_OTHER")
)
COUNT_MODIFIERS = frozenset(
    ("DAT_TIME", "DAT_RECIP", "DAT_PLACE", "DAT_OTHER", "LOC", "INST", "GOAL")
)
NO_LINKS = "-LINK_TE -LINK_NONVERBAL"
EXISTENTIAL_EXCLUSIONS = f"-INST -LOC {NO_LINKS}"

# Frame, nominative type, maximum nominatives, accusative type, and adjunct changes.
FRAME_TABLE = f"""
T       NOM            1 ACC      +GOAL
X       NOM            1 ACC      +GOAL +QUOTE
K       NOM            1 ACC      -DAT_OTHER
S       NOM            2 ACC      +GOAL
I       NOM            1 _        +GOAL
C       NOM            2 _        +DAT_RECIP -DAT_OTHER
L       NOM            2 _
R       NOM            1 _        -DAT_OTHER
E       NOM            1 _        {EXISTENTIAL_EXCLUSIONS}
M       NOM_MOBILE     1 _        +GOAL +PURPOSE
G       NOM_MOBILE     1 _        +GOAL +PURPOSE -LOC
P       NOM_MOBILE     1 ACC_PATH +GOAL +PURPOSE
W       NOM_MOBILE     1 ACC_PATH -DAT_OTHER
B       NOM_RECIPIENT  1 ACC      +DAT_RECIP -DAT_OTHER
BI      NOM_RECIPIENT  1 _        +DAT_RECIP -DAT_OTHER
RES     NOM       1 ACC      +DAT_PLACE +DAT_SURFACE +RES_INST -DAT_OTHER {EXISTENTIAL_EXCLUSIONS}
E_EVENT NOM_EVENT      1 _        {NO_LINKS}
A       NOM            2 _        +GOAL
J       NOM_STATIVE    2 _        -LINK_TE -DAT_OTHER
"""


class Function(Enum):
    NOMINATIVE = auto()
    FLOATING_COUNT = auto()
    ACCUSATIVE = auto()
    TOPIC = auto()
    LEXICAL_TOPIC = auto()
    INDEXED_NPI = auto()
    OTHER = auto()


@dataclass(frozen=True, slots=True)
class Dependent:
    category: str
    function: Function = Function.OTHER

    @property
    def fills_nominative(self) -> bool:
        return self.function in (Function.NOMINATIVE, Function.FLOATING_COUNT)


@dataclass(frozen=True, slots=True)
class ArgumentFeatures:
    nominatives: int = 0
    accusative_used: bool = False
    indexed_npi_seen: bool = False
    left_edge: bool = True

    def attach(self, dependent: Dependent) -> "ArgumentFeatures":
        return ArgumentFeatures(
            nominatives=self.nominatives + dependent.fills_nominative,
            accusative_used=self.accusative_used or dependent.function is Function.ACCUSATIVE,
            indexed_npi_seen=self.indexed_npi_seen or dependent.function is Function.INDEXED_NPI,
            left_edge=False,
        )


@dataclass(frozen=True, slots=True)
class Valence:
    nominative: str
    maximum_nominatives: int
    accusative: str | None = None
    minimum_nominatives: int = 0

    def permits(self, arguments: ArgumentFeatures, dependent: Dependent) -> bool:
        if dependent.fills_nominative:
            return arguments.nominatives < self.maximum_nominatives and (
                dependent.function is Function.FLOATING_COUNT
                or dependent.category == self.nominative
            )
        if dependent.function is Function.ACCUSATIVE:
            return dependent.category == self.accusative and not arguments.accusative_used
        return True

    def saturated(self, arguments: ArgumentFeatures) -> bool:
        return arguments.nominatives >= self.minimum_nominatives


@dataclass(frozen=True, slots=True)
class LinearOrder:
    ordered_npi: bool

    def permits(self, arguments: ArgumentFeatures, dependent: Dependent) -> bool:
        indexed_npi_precedes = self.ordered_npi and arguments.indexed_npi_seen
        match dependent.function:
            case Function.FLOATING_COUNT:
                return arguments.left_edge
            case Function.NOMINATIVE:
                return not indexed_npi_precedes
            case Function.TOPIC:
                return arguments.nominatives == 0 and not indexed_npi_precedes
            case Function.LEXICAL_TOPIC:
                return arguments.nominatives == 0 and indexed_npi_precedes
            case _:
                return True


@dataclass(frozen=True, slots=True)
class Head:
    valence: Valence
    order: LinearOrder
    dependents: tuple[Dependent, ...]

    def extensions(self, arguments: ArgumentFeatures):
        for dependent in self.dependents:
            if self.valence.permits(arguments, dependent) and self.order.permits(
                arguments, dependent
            ):
                yield dependent.category, arguments.attach(dependent)


@dataclass(frozen=True, slots=True)
class Frame:
    valence: Valence
    adjuncts: frozenset[str]
    ordered_npi: bool

    def head(
        self, *, negative: bool, controlled: bool = False, floating: str | None = None
    ) -> Head:
        valence = self.valence
        if controlled:
            valence = Valence(
                nominative=valence.nominative,
                maximum_nominatives=0,
                accusative=valence.accusative,
                minimum_nominatives=valence.minimum_nominatives,
            )
        order = LinearOrder(negative and self.ordered_npi)
        dependents = [Dependent(role) for role in sorted(self.adjuncts)]
        if valence.maximum_nominatives:
            dependents.extend(
                (
                    Dependent(valence.nominative, Function.NOMINATIVE),
                    Dependent("TOPIC", Function.TOPIC),
                )
            )
            if order.ordered_npi:
                dependents.append(Dependent("TOPIC_LEXICAL", Function.LEXICAL_TOPIC))
            if floating and not valence.minimum_nominatives:
                dependents.append(Dependent(floating, Function.FLOATING_COUNT))
        if valence.accusative:
            dependents.append(Dependent(valence.accusative, Function.ACCUSATIVE))
        if negative:
            kind = Function.INDEXED_NPI if order.ordered_npi else Function.OTHER
            dependents.extend((Dependent("NPI_FREE"), Dependent("NPI_INDEX", kind)))

        return Head(valence, order, tuple(dependents))


def frames():
    for line in FRAME_TABLE.strip().splitlines():
        name, subject, capacity, obj, *changes = line.split()
        adjuncts = DEFAULT_ADJUNCTS - {role[1:] for role in changes if role.startswith("-")}
        adjuncts |= {role[1:] for role in changes if role.startswith("+")}
        yield (
            name,
            Frame(
                valence=Valence(
                    nominative=subject,
                    maximum_nominatives=int(capacity),
                    minimum_nominatives=int(subject == "NOM_EVENT"),
                    accusative=obj if obj != "_" else None,
                ),
                adjuncts=adjuncts,
                ordered_npi=name not in {"E", "E_EVENT"},
            ),
        )
