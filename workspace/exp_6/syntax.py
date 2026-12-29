from collections import defaultdict
from collections.abc import Callable
from functools import cache
from pathlib import Path

from llm_linguistics.chart import Rule

from .feature_rules import FeatureRules
from .features import COUNT_MODIFIERS, Frame, frames


class Productions:
    def __init__(self) -> None:
        self.rules: dict[str, list[Rule]] = defaultdict(list)
        self.features = FeatureRules()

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
    @cache
    def floating(modifiers: frozenset[str]) -> str:
        gap = "COUNT_MODIFIERS_" + "_".join(sorted(modifiers))
        label = f"FLOAT_{gap}"
        grammar.add(gap)
        for role in ("@ADV", *sorted(modifiers)):
            grammar.add(gap, gap, role)
        for kind in COUNTED_SUBJECTS:
            grammar.declare(
                """
                {head} -> {gap} COUNT_{kind}
                {head} -> {gap} NP_CORE_{kind} FLOAT_SUBJECT_MARKER {gap} COUNT_{kind}
                """,
                head=label,
                gap=gap,
                kind=kind,
            )
        return label

    def arguments(frame: Frame, negative: bool, *, controlled: bool = False) -> str:
        count = (
            None
            if controlled or frame.valence.minimum_nominatives
            else floating(frame.adjuncts & COUNT_MODIFIERS)
        )
        return grammar.features.start(
            frame.head(negative=negative, controlled=controlled, floating=count)
        )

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


def compile_syntax() -> FeatureRules:
    grammar = Productions()
    grammar.expand("phrases")
    nominals(grammar)
    predicates(grammar)
    grammar.features.phrases = dict(grammar.rules)
    return grammar.features
