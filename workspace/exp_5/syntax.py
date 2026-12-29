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
        adjunct = adjunct_set(roles)
        subjects = 0 if controlled else frame.subjects
        needs_subject = frame.subject == "NOM_EVENT"
        indexed = polarity == "neg" and frame.indexed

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
                if needs_subject:
                    add(state(subject + 1, obj, 0), here, "TOPIC_EVENT")
            if frame.object and not obj:
                add(state(subject, 1, locked), here, frame.object)
            if polarity == "neg":
                add(here, here, "NPI_FREE")
                add(state(subject, obj, int(indexed)), here, "NPI_INDEX")
        return category

    return arguments


FINITE_FORMS = ("plain", "polite", "cond", "nonpast", "past")
VERB_FORMS = (*FINITE_FORMS, "te", "directive")
DESCRIPTOR_FORMS = (*FINITE_FORMS, "te", "adnom")


def verb_rules(add: Add, frame: str, form: str, polarity: str) -> str:
    verb = f"VERB_{frame}_{form}_{polarity}"
    ending = f"{form}_{polarity}"
    add(verb, f"@V{frame}_{ending}")

    def attach(sources: tuple[str, ...], link: str, *tails: str) -> None:
        for source, tail in product(sources, tails):
            add(verb, f"VERB_{source}_{link}", *tail.split())

    attach(
        (frame,),
        "te_pos",
        f"@AUX_{ending}",
        f"は @AUX_{ending}",
        f"も @AUX_{ending}",
        f"@AUX_PASS_{ending}",
    )
    attach((frame,), "stem_pos", f"@COMPOUND_{ending}")
    if frame in MONOVALENT_COMPOUNDS:
        attach((frame,), "stem_pos", f"@COMPOUND_I_{ending}")
    if frame in VERBS:
        attach((frame,), "stem_pos", f"@EASE_{ending}")
    beneficiaries = BENEFACTIVE.get(frame, ())
    attach(beneficiaries, "te_pos", f"@WISH_{ending}", f"@RECEIVE_{ending}")
    if frame == "T":
        attach((*VERBS, "B", "BI"), "te_pos", f"@AUX_CAUS_{ending}")
    if frame == "RES":
        attach(("T", "X", "K"), "te_pos", f"@RESULT_{ending}")
    if polarity == "neg":
        attach(beneficiaries, "naide_neg", f"@WISH_{form}_pos")
        attach((frame,), "naide_neg", f"@AUX_{form}_pos")
        if form in ("plain", "polite"):
            for link in ("te_pos", "te_neg"):
                attach((frame,), link, f"は @OBLIGATION_{form}")
    if form == "polite":
        attach((frame,), "te_pos" if polarity == "pos" else "naide_neg", "@REQUEST")
    return verb


def predicates(add: Add) -> None:
    arguments = argument_lists(add)
    for (name, frame), polarity in product(FRAMES.items(), ("pos", "neg")):
        args = arguments(frame, polarity)
        nominal = name in {"A", "J"}
        event = name == "E_EVENT"
        verbal = not (nominal or event)
        if verbal:
            appearance = f"APPEARANCE_{name}"
            if polarity == "pos":
                for link in ("stem_pos", "te_pos"):
                    add(appearance, f"VERB_{name}_{link}", "そう")
                add("ROOT", args, appearance)
            projections = (
                *((form, f"COP_{form}") for form in FINITE_FORMS),
                ("te_nonverbal", "COP_te"),
                ("adnom", "NA_adnom"),
            )
            for output, copula in projections:
                add(f"CLAUSE_{output}", args, appearance, f"@{copula}_{polarity}")
        if nominal:
            adjective, na = ("A", "@NA") if name == "A" else ("A_STAT", "@NA_STAT")
            if polarity == "pos":
                add("CLAUSE_bare", args, na)
                if name == "A":
                    add("CLAUSE_bare", args, "NP")
            for form in DESCRIPTOR_FORMS:
                pred = f"PRED_{name}_{form}_{polarity}"
                output = "te_nonverbal" if form == "te" else form
                add(f"CLAUSE_{output}", args, pred)
                ending = f"{form}_{polarity}"
                if name == "A":
                    add(pred, "NP", f"@COP_{ending}")
                copula = "NA" if form == "adnom" else "COP"
                for rhs in ((f"@{adjective}_{ending}",), (na, f"@{copula}_{ending}")):
                    add(pred, *rhs)
                    if polarity == "pos":
                        add(f"CLAUSE_{form}", args, "@SCALE_ADV", *rhs)
            continue

        for form in (*VERB_FORMS, "stem" if polarity == "pos" else "naide"):
            form_key = f"{form}_{polarity}"
            output = {
                "te": "te" if event else "te_verbal",
                "past": "verbal_past",
                "nonpast": "verbal_nonpast",
            }.get(form, form)
            if event:
                pred = f"@EXIST_EVENT_{form_key}"
            else:
                pred = verb_rules(add, name, form, polarity)
                if name == "E":
                    alternative = f"PRED_E_{form_key}"
                    add(alternative, pred)
                    add(alternative, f"@EXIST_{form_key}")
                    pred = alternative
                if form == "stem":
                    add("CLAUSE_controlled_stem", arguments(frame, polarity, controlled=True), pred)
            add(f"CLAUSE_{output}", args, pred)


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
