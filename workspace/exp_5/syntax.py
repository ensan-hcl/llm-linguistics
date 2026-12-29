from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from itertools import count, product
from pathlib import Path

from llm_linguistics.chart import Rule

Add = Callable[..., None]
TRANSITIVE = ("T", "X", "K", "S")
INTRANSITIVE = ("I", "C", "L", "R", "E", "M", "G")
MOTION = ("P", "W", "G", "M")
VERBS = tuple(dict.fromkeys((*TRANSITIVE, *INTRANSITIVE, *MOTION)))
BENEFACTIVE = {"B": TRANSITIVE, "BI": INTRANSITIVE, **{frame: (frame,) for frame in MOTION}}
DERIVED = {"T": (*VERBS, "B", "BI"), "RES": ("T", "X", "K")}
MONOVALENT_COMPOUNDS = frozenset(INTRANSITIVE + MOTION)
DEFAULT_ADJUNCTS = frozenset(
    ["ARG", "DAT_TIME", "INST", "LOC", "LINK_TE", "LINK_NONVERBAL", "DAT_OTHER"]
)
COUNT_INTERRUPTERS = frozenset(
    ["DAT_TIME", "DAT_RECIP", "DAT_PLACE", "DAT_OTHER", "LOC", "INST", "GOAL"]
)
NOMINAL_TYPES = "PLACE LOC RECIPIENT TIME EVENT PATH MOBILE HUMAN SURFACE INSTRUMENT BOOK ANIMAL"
COUNT_TYPES = ("HUMAN", "BOOK", "ANIMAL")
SUBJECT_COUNT_TYPES = ("HUMAN", "ANIMAL")
NO_LINKS = "LINK_TE LINK_NONVERBAL"
EXISTENTIAL = f"INST LOC {NO_LINKS}"


@dataclass(frozen=True)
class Frame:
    subject: str = "NOM"
    object: str = ""
    subjects: int = 1
    allow: str = ""
    exclude: str = ""
    indexed: bool = True

    def adjuncts(self) -> frozenset[str]:
        return (DEFAULT_ADJUNCTS - set(self.exclude.split())) | set(self.allow.split())


FRAMES = {
    "T": Frame(object="ACC", allow="GOAL"),
    "X": Frame(object="ACC", allow="GOAL QUOTE"),
    "K": Frame(object="ACC", exclude="DAT_OTHER"),
    "S": Frame(object="ACC", subjects=2, allow="GOAL"),
    "I": Frame(allow="GOAL"),
    "C": Frame(subjects=2, allow="DAT_RECIP", exclude="DAT_OTHER"),
    "L": Frame(subjects=2),
    "R": Frame(exclude="DAT_OTHER"),
    "E": Frame(exclude=EXISTENTIAL, indexed=False),
    "M": Frame("NOM_MOBILE", allow="GOAL PURPOSE"),
    "G": Frame("NOM_MOBILE", allow="GOAL PURPOSE", exclude="LOC"),
    "P": Frame("NOM_MOBILE", "ACC_PATH", allow="GOAL PURPOSE"),
    "W": Frame("NOM_MOBILE", "ACC_PATH", exclude="DAT_OTHER"),
    "B": Frame("NOM_RECIPIENT", "ACC", allow="DAT_RECIP", exclude="DAT_OTHER"),
    "BI": Frame("NOM_RECIPIENT", allow="DAT_RECIP", exclude="DAT_OTHER"),
    "RES": Frame(
        object="ACC", allow="DAT_PLACE DAT_SURFACE RES_INST", exclude=f"DAT_OTHER {EXISTENTIAL}"
    ),
    "E_EVENT": Frame("NOM_EVENT", exclude=NO_LINKS, indexed=False),
    "A": Frame(subjects=2, allow="GOAL"),
    "J": Frame("NOM_STATIVE", subjects=2, exclude="LINK_TE DAT_OTHER"),
}


def nominals(add: Add) -> None:
    for kind in ("", *(f"_{kind}" for kind in NOMINAL_TYPES.split())):
        noun = f"NP_CORE{kind}"
        add(noun, f"@N{kind}")
        add(noun, "NOMINAL_PREFIX", noun)
        add(noun, noun, "NOMINAL_FOCUS")
        add(noun, noun, "COORDINATOR", noun)
        for marker in ("と", "や"):
            add(noun, noun, marker, noun, marker)
    for kind in COUNT_TYPES:
        typed = f"NP_CORE_{kind}"
        add(typed, f"COUNT_{kind}", "の", typed)
        add("NP_CORE", typed)
        add("NP_CORE_MOBILE", typed)
        add("ACC", typed, "を", f"COUNT_{kind}")
    for kind in SUBJECT_COUNT_TYPES:
        add("NP_CORE_RECIPIENT", f"NP_CORE_{kind}")
    add("ACC", "NP", "を", "COUNT_OTHER")
    for kind in ("OTHER", *COUNT_TYPES):
        add("COUNT", f"COUNT_{kind}")
        counter = "COUNTER" if kind == "OTHER" else f"COUNTER_{kind}"
        add(f"COUNT_{kind}", "CARDINAL", f"@{counter}")
    lower = "@KANJI_DIGIT"
    for unit in "十百千万億兆":
        number = f"KANJI_NUMBER_{unit}"
        add(number, lower)
        prefixes = ("@KANJI_DIGIT",) if unit in "十百千" else ("KANJI_NUMBER_千", "DECIMAL")
        for prefix, rest in product(((), *((p,) for p in prefixes)), ((), (lower,))):
            add(number, *prefix, unit, *rest)
        lower = number


def argument_lists(add: Add):
    identifiers = count(1)

    @cache
    def adjunct_set(roles: frozenset[str]) -> str:
        category = "ADJUNCT_" + "_".join(sorted(roles))
        for role in sorted(roles):
            add(category, role)
        return category

    @cache
    def floating(roles: frozenset[str]) -> str:
        modifier = "COUNT_MOD_" + "_".join(sorted(roles))
        count = "FLOAT_" + modifier
        add(modifier)
        for role in ("@ADV", *sorted(roles)):
            add(modifier, modifier, role)
        for kind in SUBJECT_COUNT_TYPES:
            add(count, modifier, f"COUNT_{kind}")
            add(
                count,
                modifier,
                f"NP_CORE_{kind}",
                "FLOAT_SUBJECT_MARKER",
                modifier,
                f"COUNT_{kind}",
            )
        return count

    @cache
    def arguments(frame: Frame, polarity: str, *, controlled: bool = False) -> str:
        # The state records consumed nominatives, a consumed object, and the NPI lock.
        category = f"ARGS_{next(identifiers)}"
        roles = frame.adjuncts()
        subjects = 0 if controlled else frame.subjects
        needs_subject = frame.subject == "NOM_EVENT"
        negative = polarity == "neg"
        indexed = negative and frame.indexed
        if negative:
            roles |= {"NPI_FREE"} if indexed else {"NPI_FREE", "NPI_INDEX"}
        adjunct = adjunct_set(roles)

        def state(subject: int, obj: int, locked: int) -> str:
            return f"{category}_{subject}_{obj}_{locked}"

        add(state(0, 0, 0))
        if subjects and not needs_subject:
            add(state(1, 0, 0), floating(roles & COUNT_INTERRUPTERS))
        for subject, obj, locked in product(
            range(subjects + 1), range(1 + bool(frame.object)), range(1 + indexed)
        ):
            here = state(subject, obj, locked)
            if subject or not needs_subject:
                add(category, here)
            add(here, here, adjunct)
            if subject == 0 and subjects:
                add(here, here, "TOPIC_LEXICAL" if locked else "TOPIC")
            if subject < subjects and not locked:
                add(state(subject + 1, obj, 0), here, frame.subject)
            if frame.object and not obj:
                add(state(subject, 1, locked), here, frame.object)
            if indexed:
                add(state(subject, obj, 1), here, "NPI_INDEX")
        return category

    return arguments


FINITE_FORMS = ("plain", "polite", "cond", "nonpast", "past")
VERBAL_FORMS = (*FINITE_FORMS, "te", "directive")
DESCRIPTOR_FORMS = (*FINITE_FORMS, "te", "adnom")
POLARITIES = ("pos", "neg")
VERBAL_CLAUSE = {"te": "te_verbal", "past": "verbal_past", "nonpast": "verbal_nonpast"}
COPULAR_CLAUSE = {"te": "te_nonverbal"}


def verbal_suffixes(add: Add, frame: str) -> list[tuple[str, str]]:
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
    add: Add, name: str, args: str, polarity: str, suffixes: list[tuple[str, str]]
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


def descriptors(add: Add, name: str, args: str, polarity: str) -> None:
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


def predicates(add: Add) -> None:
    arguments = argument_lists(add)
    for name, frame in FRAMES.items():
        if name in {"A", "J"}:
            for polarity in POLARITIES:
                descriptors(add, name, arguments(frame, polarity), polarity)
        else:
            suffixes = [] if name == "E_EVENT" else verbal_suffixes(add, name)
            for polarity in POLARITIES:
                verbal_predicates(add, name, arguments(frame, polarity), polarity, suffixes)
            if name != "E_EVENT":
                controlled = arguments(frame, "pos", controlled=True)
                add("CLAUSE_controlled_stem", controlled, f"VERB_{name}_stem_pos")


def compile_syntax() -> dict[str, list[Rule]]:
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(lhs: str, *rhs: str) -> None:
        rules[lhs].append(rhs)

    for line in Path(__file__).with_name("phrases.cfg").read_text().splitlines():
        if line and not line.startswith("#"):
            lhs, alternatives = line.split(" -> ", 1)
            for rhs in alternatives.split("|"):
                add(lhs, *rhs.split())
    nominals(add)
    predicates(add)
    return dict(rules)
