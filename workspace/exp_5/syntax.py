from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from itertools import count, product
from pathlib import Path

from llm_linguistics.chart import Rule


class Productions:
    def __init__(self) -> None:
        self.rules: dict[str, list[Rule]] = defaultdict(list)
        source = Path(__file__).with_name("phrases.cfg").read_text()
        self.schemas = dict(
            section.split("]\n", 1) for section in source.removeprefix("[").split("\n[")
        )

    def expand(self, schema: str, **features: str) -> None:
        self.declare(self.schemas[schema], **features)

    def add(self, head: str, *rhs: str) -> None:
        self.rules[head].append(rhs)

    def declare(self, source: str, **features: str) -> None:
        for line in source.format_map(features).splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                head, rhs = line.split("->", 1)
                for alternative in rhs.split("|"):
                    self.add(head.strip(), *alternative.split())


DEFAULT_ADJUNCTS = frozenset(
    ("ARG", "DAT_TIME", "INST", "LOC", "LINK_TE", "LINK_NONVERBAL", "DAT_OTHER")
)
COUNT_MODIFIERS = frozenset(
    ("DAT_TIME", "DAT_RECIP", "DAT_PLACE", "DAT_OTHER", "LOC", "INST", "GOAL")
)
NO_LINKS = "-LINK_TE -LINK_NONVERBAL"
EXISTENTIAL_EXCLUSIONS = f"-INST -LOC {NO_LINKS}"

# Frame, nominative, capacity, accusative, and changes to the default adjuncts.
FRAME_TABLE = f"""
T  NOM            1 ACC      +GOAL
X  NOM            1 ACC      +GOAL +QUOTE
K  NOM            1 ACC      -DAT_OTHER
S  NOM            2 ACC      +GOAL
I  NOM            1 _        +GOAL
C  NOM            2 _        +DAT_RECIP -DAT_OTHER
L  NOM            2 _
R  NOM            1 _        -DAT_OTHER
E  NOM            1 _        {EXISTENTIAL_EXCLUSIONS}
M  NOM_MOBILE     1 _        +GOAL +PURPOSE
G  NOM_MOBILE     1 _        +GOAL +PURPOSE -LOC
P  NOM_MOBILE     1 ACC_PATH +GOAL +PURPOSE
W  NOM_MOBILE     1 ACC_PATH -DAT_OTHER
B  NOM_RECIPIENT  1 ACC      +DAT_RECIP -DAT_OTHER
BI NOM_RECIPIENT  1 _        +DAT_RECIP -DAT_OTHER
RES NOM           1 ACC      +DAT_PLACE +DAT_SURFACE +RES_INST -DAT_OTHER {EXISTENTIAL_EXCLUSIONS}
E_EVENT NOM_EVENT 1 _        {NO_LINKS}
A  NOM            2 _        +GOAL
J  NOM_STATIVE    2 _        -LINK_TE -DAT_OTHER
"""


@dataclass(frozen=True)
class Frame:
    subject: str
    capacity: int
    object: str
    adjuncts: frozenset[str]
    ordered_npi: bool


def frames():
    for line in FRAME_TABLE.strip().splitlines():
        name, subject, capacity, object_role, *changes = line.split()
        adjuncts = DEFAULT_ADJUNCTS - {role[1:] for role in changes if role.startswith("-")}
        adjuncts |= {role[1:] for role in changes if role.startswith("+")}
        yield (
            name,
            Frame(
                subject=subject,
                capacity=int(capacity),
                object=object_role if object_role != "_" else "",
                adjuncts=adjuncts,
                ordered_npi=name not in {"E", "E_EVENT"},
            ),
        )


TYPES = (
    "",
    "_PLACE",
    "_LOC",
    "_RECIPIENT",
    "_TIME",
    "_EVENT",
    "_PATH",
    "_MOBILE",
    "_HUMAN",
    "_SURFACE",
    "_INSTRUMENT",
    "_BOOK",
    "_ANIMAL",
)
COUNTED = ("HUMAN", "ANIMAL", "BOOK")
COUNTED_SUBJECTS = ("HUMAN", "ANIMAL")


def nominals(grammar: Productions) -> None:
    for kind in TYPES:
        grammar.expand("nominal_head", kind=kind)
    for kind in COUNTED:
        grammar.expand("counted_head", kind=kind)
    for kind in COUNTED_SUBJECTS:
        grammar.add("NP_CORE_RECIPIENT", f"NP_CORE_{kind}")
    for kind in ("OTHER", *COUNTED):
        counter = "COUNTER" if kind == "OTHER" else f"COUNTER_{kind}"
        grammar.declare(
            "COUNT -> COUNT_{kind}\nCOUNT_{kind} -> CARDINAL @{counter}", kind=kind, counter=counter
        )
    lower = "@KANJI_DIGIT"
    for unit in "十百千万億兆":
        number = f"KANJI_NUMBER_{unit}"
        grammar.add(number, lower)
        prefixes = ("", "@KANJI_DIGIT") if unit in "十百千" else ("", "KANJI_NUMBER_千", "DECIMAL")
        for prefix in prefixes:
            grammar.declare(
                "{number} -> {left} {unit} | {left} {unit} {lower}",
                number=number,
                left=prefix,
                unit=unit,
                lower=lower,
            )
        lower = number


def case_lists(grammar: Productions):
    identifiers = count()

    @cache
    def gap(roles: frozenset[str]) -> str:
        label = f"GAP_{next(identifiers)}"
        grammar.add(label)
        for role in sorted(roles):
            grammar.add(label, label, role)
        return label

    @cache
    def floating(roles: frozenset[str]) -> str:
        between = gap(roles | {"@ADV"})
        label = f"FLOAT_{between}"
        for kind in COUNTED_SUBJECTS:
            grammar.declare(
                """
                {head} -> {gap} COUNT_{kind}
                {head} -> {gap} NP_CORE_{kind} FLOAT_SUBJECT_MARKER {gap} COUNT_{kind}
                """,
                head=label,
                gap=between,
                kind=kind,
            )
        return label

    @cache
    def arguments(frame: Frame, negative: bool, *, controlled: bool = False) -> str:
        label = f"ARGS_{next(identifiers)}"
        nominative_limit = 0 if controlled else frame.capacity
        requires_nominative = frame.subject == "NOM_EVENT"
        ordered_npi = negative and frame.ordered_npi
        adjuncts = frame.adjuncts
        if negative:
            adjuncts |= {"NPI_FREE"} if ordered_npi else {"NPI_FREE", "NPI_INDEX"}

        nominative_counts = range(int(requires_nominative), nominative_limit + 1)
        indexed_npi_options = (False, True) if ordered_npi else (False,)
        # The first indexed NPI closes nominative positions. The object can occur on either side.
        for nominative_count, has_indexed_npi in product(nominative_counts, indexed_npi_options):
            core_arguments = (frame.subject,) * nominative_count
            if has_indexed_npi:
                core_arguments += ("NPI_INDEX",)
            subject_realizations = [((), core_arguments)]
            if nominative_count and not requires_nominative:
                floating_subject = floating(adjuncts & COUNT_MODIFIERS)
                subject_realizations.append(((floating_subject,), core_arguments[1:]))

            for initial_constituents, remaining_arguments in subject_realizations:
                argument_sequences = [remaining_arguments]
                if frame.object:
                    argument_sequences.extend(
                        remaining_arguments[:position]
                        + (frame.object,)
                        + remaining_arguments[position:]
                        for position in range(len(remaining_arguments) + 1)
                    )
                for sequence in argument_sequences:
                    parts = list(initial_constituents)
                    seen_nominative = bool(initial_constituents)
                    after_indexed_npi = False
                    for argument in (*sequence, ""):
                        allowed_modifiers = adjuncts
                        if after_indexed_npi:
                            allowed_modifiers |= {"NPI_INDEX"}
                        if nominative_limit and not seen_nominative:
                            allowed_modifiers |= {"TOPIC_LEXICAL" if after_indexed_npi else "TOPIC"}
                        parts.append(gap(allowed_modifiers))
                        if argument:
                            parts.append(argument)
                        seen_nominative |= argument == frame.subject
                        after_indexed_npi |= argument == "NPI_INDEX"
                    grammar.add(label, *parts)
        return label

    return arguments


TRANSITIVE = ("T", "X", "K", "S")
INTRANSITIVE = ("I", "C", "L", "R", "E", "M", "G")
MOTION = ("P", "W", "G", "M")
VERBS = tuple(dict.fromkeys((*TRANSITIVE, *INTRANSITIVE, *MOTION)))
BENEFACTIVE = {"B": TRANSITIVE, "BI": INTRANSITIVE, **{frame: (frame,) for frame in MOTION}}
DERIVED = {"T": (*VERBS, "B", "BI"), "RES": ("T", "X", "K")}
MONOVALENT_COMPOUNDS = frozenset(INTRANSITIVE + MOTION)

FINITE_FORMS = ("plain", "polite", "cond", "nonpast", "past")
VERBAL_FORMS = (*FINITE_FORMS, "te", "directive")
DESCRIPTOR_FORMS = (*FINITE_FORMS, "te", "adnom")
POLARITIES = ("pos", "neg")
VERBAL_CLAUSE = {"te": "te_verbal", "past": "verbal_past", "nonpast": "verbal_nonpast"}
COPULAR_CLAUSE = {"te": "te_nonverbal"}


def verbal_suffixes(add: Callable[..., None], frame: str) -> list[tuple[str, str]]:
    te, stem = f"VERB_{frame}_te_pos", f"VERB_{frame}_stem_pos"
    focused = f"TE_AUX_INPUT_{frame}"
    add(focused, te, "AUX_FOCUS")
    suffixes = [(focused, "AUX"), (te, "AUX_PASS"), (stem, "COMPOUND")]
    if frame in MONOVALENT_COMPOUNDS:
        suffixes.append((stem, "COMPOUND_I"))
    if frame in VERBS:
        suffixes.append((stem, "EASE"))
    for group, bases, endings in (
        ("BENEFACTIVE_TE", BENEFACTIVE.get(frame, ()), ("WISH", "RECEIVE")),
        ("DERIVED_TE", DERIVED.get(frame, ()), ("AUX_CAUS",) if frame == "T" else ("ARU",)),
    ):
        if bases:
            source = f"{group}_{frame}"
            for verb in bases:
                add(source, f"VERB_{verb}_te_pos")
            suffixes.extend((source, ending) for ending in endings)
    return suffixes


def verbal_predicates(
    add: Callable[..., None], name: str, args: str, polarity: str, suffixes: list[tuple[str, str]]
) -> None:
    positive = polarity == "pos"
    event = name == "E_EVENT"
    if not event:
        appearance = f"APPEARANCE_{name}"
        if positive:
            add("ROOT", args, appearance)
            for link in ("stem_pos", "te_pos"):
                add(appearance, f"VERB_{name}_{link}", "そう")
        for form in DESCRIPTOR_FORMS:
            clause = COPULAR_CLAUSE.get(form, form)
            copula = "NA" if form == "adnom" else "COP"
            add(f"CLAUSE_{clause}", args, appearance, f"@{copula}_{form}_{polarity}")
    for form in (*VERBAL_FORMS, "stem" if positive else "naide"):
        ending = f"{form}_{polarity}"
        clause = form if form == "te" and event else VERBAL_CLAUSE.get(form, form)
        if event:
            if form != "naide":
                add(f"CLAUSE_{clause}", args, f"@ARU_{ending}")
            continue
        verb = f"VERB_{name}_{ending}"
        add(verb, f"@V{name}_{ending}")
        for source, suffix in suffixes:
            add(verb, source, f"@{suffix}_{ending}")
        if not positive:
            naide = f"VERB_{name}_naide_neg"
            add(verb, naide, f"@AUX_{form}_pos")
            for source in BENEFACTIVE.get(name, ()):
                add(verb, f"VERB_{source}_naide_neg", f"@WISH_{form}_pos")
            if form in ("plain", "polite"):
                for link_polarity in POLARITIES:
                    add(verb, f"VERB_{name}_te_{link_polarity}", "は", f"@OBLIGATION_{form}")
        if form == "polite":
            link = "te_pos" if positive else "naide_neg"
            add(verb, f"VERB_{name}_{link}", "@REQUEST")
        if form != "naide":
            add(f"CLAUSE_{clause}", args, verb)


def descriptors(add: Callable[..., None], name: str, args: str, polarity: str) -> None:
    adjective, na = ("A", "@NA") if name == "A" else ("A_STAT", "@NA_STAT")
    if polarity == "pos":
        add("CLAUSE_bare", args, na)
        if name == "A":
            add("CLAUSE_bare", args, "NP")
    for form in DESCRIPTOR_FORMS:
        ending = f"{form}_{polarity}"
        copula = "NA" if form == "adnom" else "COP"
        descriptor = f"DESCRIPTOR_{name}_{ending}"
        adjective_form = "plain" if form == "adnom" else form
        add(descriptor, f"@{adjective}_{adjective_form}_{polarity}")
        add(descriptor, na, f"@{copula}_{ending}")
        clause = f"CLAUSE_{COPULAR_CLAUSE.get(form, form)}"
        add(clause, args, descriptor)
        if name == "A":
            add(clause, args, "NP", f"@COP_{ending}")
        if polarity == "pos":
            add(f"CLAUSE_{form}", args, "@SCALE_ADV", descriptor)


def predicates(grammar: Productions) -> None:
    arguments = case_lists(grammar)
    for name, frame in frames():
        if name in {"A", "J"}:
            for polarity in POLARITIES:
                descriptors(grammar.add, name, arguments(frame, polarity == "neg"), polarity)
        else:
            suffixes = [] if name == "E_EVENT" else verbal_suffixes(grammar.add, name)
            for polarity in POLARITIES:
                args = arguments(frame, polarity == "neg")
                verbal_predicates(grammar.add, name, args, polarity, suffixes)
            if name != "E_EVENT":
                controlled = arguments(frame, False, controlled=True)
                grammar.add("CLAUSE_controlled_stem", controlled, f"VERB_{name}_stem_pos")


def compile_syntax() -> dict[str, list[Rule]]:
    grammar = Productions()
    grammar.expand("phrases")
    nominals(grammar)
    predicates(grammar)
    return dict(grammar.rules)
