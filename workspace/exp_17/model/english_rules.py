from collections import defaultdict
from collections.abc import Callable

from llm_linguistics.chart import Rule

from .nominal import INANIMATE, NONPERSON, OPEN, REFERENT_KINDS, Nominal, overlaps

AGREEMENT = ("first", "third", "plural")


def build_rules() -> dict[str, list[Rule]]:
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(head: str, *alternatives: str) -> None:
        rules[head].extend(tuple(alt.split()) for alt in alternatives)

    add("ROOT", "CLAUSE", "QUESTION", "COMMAND", "@CLAUSE_ADVERB ROOT")
    add("CLAUSE", "SIMPLE", "CLAUSE @COORD SIMPLE", "PP @COMMA SIMPLE")
    add_existentials(add)
    add(
        "QUESTION",
        "@WH_ADJUNCT QUESTION",
        "@WH_GAP INV_GAP",
        "@WHDET SINGULAR INV_GAP",
        "@WHDET PLURAL INV_GAP",
    )
    add("INV_GAP", "INV_GAP @COORD GAP_CLAUSE")
    for feature in AGREEMENT:
        subject = f"SUBJ_{feature}"
        add(
            "INV_GAP",
            f"@DO_{feature} {subject} GAP_BARE",
            f"@BE_{feature} {subject} GAP_PROGRESSIVE",
            f"@HAVE_{feature} {subject} GAP_PART",
            f"@MODAL {subject} GAP_BARE",
            f"@DO_{feature} {subject} @NEG GAP_BARE",
            f"@HAVE_{feature} {subject} @NEG GAP_PART",
        )
    add(
        "QUESTION",
        "@WH_SUBJECT PRED_third",
        "@WH_SUBJECT PRED_plural",
        "@WHDET SINGULAR PRED_third",
        "@WHDET PLURAL PRED_plural",
    )
    add("COMMAND", "BARE", "@DO_plural @NEG BARE")
    add("SINGULAR", "@N_SG", "@ADJ SINGULAR")
    add("PLURAL", "@N_PL", "@ADJ PLURAL")
    add("MASS", "@N_MASS", "@ADJ MASS")
    add(
        "NP_SG",
        "@DET_SG SINGULAR",
        "@DET_ANY SINGULAR",
        "@NAME",
        "MASS",
        "@DET_ANY MASS",
        "LOTS MASS",
        "NP_SG PP",
    )
    add(
        "NP_PL",
        "PLURAL",
        "@DET_PL PLURAL",
        "@CARD_PL PLURAL",
        "@DET_ANY PLURAL",
        "@DET_ANY @CARD_PL PLURAL",
        "@DEM_PL @CARD_PL PLURAL",
        "MEASURE PLURAL",
        "NP_PL PP",
    )
    add("SUBJ_first", "@SUBJ_first")
    add("SUBJ_third", "@SUBJ_third", "NP_SG")
    add("SUBJ_plural", "@SUBJ_plural", "NP_PL", "CONJ_NP @COORD CONJ_NP")
    add("CONJ_NP", "NP_SG", "NP_PL", "@SUBJ_first", "@SUBJ_third", "@SUBJ_plural")
    add("OBJECT", "NP_SG", "NP_PL", "@OBJ", "OBJECT PP", "OBJECT @COORD OBJECT")
    add("PP", "@PREP OBJECT", "@PREP @BARE_PLACE", "@BY @TRANSPORT")
    add("LOC_PP", "@LOC OBJECT", "@LOC @BARE_PLACE")
    add("END_ADVERBS", "@ADVERB", "@ADVERB END_ADVERBS")
    add("TAIL", "", "OBJECT TAIL", "PP TAIL", "END_ADVERBS", "@TIME @TIME_UNIT TAIL")
    add("TAIL", "@SUBORD CLAUSE", "CLAUSE", "EMBED", "INFINITIVE")
    add("BCOMP", "@ADJ", "@STATE_ADJ", "OBJECT", "LOC_PP", "PROGRESSIVE", "PARTICIPLE")
    add("BCOMP", "PREPOSITIONAL_PASSIVE")
    add("BCOMP", "@TOUGH_ADJ @TO GAP_BARE", "@RAISING_ADJ INFINITIVE")
    add("PREPOSITIONAL_PASSIVE", "@V_PART @PREP", "@V_PART @PREP @BY OBJECT")
    add("BCOMP", "@ADVERB BCOMP", "BCOMP PP", "BCOMP @ADVERB")
    add("BARE", "@V_BASE TAIL", "@CONTROL_BASE OBJECT BARE", "@ADVERB BARE", "@BE_BASE BCOMP")
    add("BARE", "@HAVE_BASE PERFECT")
    add("INFINITIVE", "@TO BARE")
    add("PROGRESSIVE", "@V_ING TAIL", "@BE_ING BCOMP")
    add("PARTICIPLE", "@V_PART TAIL", "@BE_PART BCOMP")
    add("PERFECT", "PARTICIPLE", "@ADVERB PERFECT")
    add("EMBED", "@WH_GAP GAP_CLAUSE", "@WH_ADJUNCT SIMPLE")
    add(
        "GAP_TAIL",
        "",
        "@PREP",
        "PP GAP_TAIL",
        "END_ADVERBS",
        "CLOSED_ADJUNCT",
        "@PREP CLOSED_ADJUNCT",
    )
    add("CLOSED_ADJUNCT", "@ADJUNCT_C ADJUNCT_PROGRESSIVE", "@ADJUNCT_C CLAUSE")
    add("ADJUNCT_PROGRESSIVE", "@COMPLETE_PROGRESSIVE TAIL", "@V_ING OBJECT TAIL", "@V_ING PP TAIL")
    add("STRANDED", "@PREP", "PP STRANDED", "@PREP CLOSED_ADJUNCT")
    for head, form in (("GAP_BARE", "BASE"), ("GAP_PART", "PART"), ("GAP_PROGRESSIVE", "ING")):
        add(head, f"@OPEN_{form} GAP_TAIL", f"@V_{form} STRANDED")
    add("GAP_CONTENT", "GAP_CLAUSE", "@DECLARATIVE_C GAP_CLAUSE")
    for head, form in (("GAP_BARE", "BASE"), ("GAP_PART", "PART"), ("GAP_PROGRESSIVE", "ING")):
        add(head, f"@BRIDGE_{form} GAP_CONTENT", f"@BRIDGE_OUT_{form} @OUT GAP_CONTENT")
    for group in AGREEMENT:
        predicate = f"GAP_PRED_{group}"
        suffix = "SG" if group == "third" else "BASE"
        add("GAP_CLAUSE", f"SUBJ_{group} {predicate}")
        add("EMBED", f"@WH_GAP {predicate}")
        add(
            predicate,
            f"@OPEN_{suffix} GAP_TAIL",
            "@OPEN_PAST GAP_TAIL",
            f"@V_{suffix} STRANDED",
            "@V_PAST STRANDED",
            f"@BRIDGE_{suffix} GAP_CONTENT",
            f"@BRIDGE_OUT_{suffix} @OUT GAP_CONTENT",
            "@BRIDGE_PAST GAP_CONTENT",
            "@BRIDGE_OUT_PAST @OUT GAP_CONTENT",
            f"@DO_{group} GAP_BARE",
            f"@DO_{group} @NEG GAP_BARE",
            f"@BE_{group} GAP_PROGRESSIVE",
            f"@BE_{group} @NEG GAP_PROGRESSIVE",
            f"@HAVE_{group} GAP_PART",
            f"@HAVE_{group} @NEG GAP_PART",
            "@MODAL GAP_BARE",
            "@MODAL @NEG GAP_BARE",
            f"@PREVERBAL {predicate}",
        )
    for group in AGREEMENT:
        subject = f"SUBJ_{group}"
        head = f"PRED_{group}"
        suffix = "SG" if group == "third" else "BASE"
        add("SIMPLE", f"{subject} {head}", f"@FOCUS {subject} {head}")
        add("EMBED", f"@WH {subject} @BE_{group}")
        add(
            head,
            f"@V_{suffix} TAIL",
            "@V_PAST TAIL",
            f"@CONTROL_{suffix} OBJECT BARE",
            "@CONTROL_PAST OBJECT BARE",
            f"@LINK_{suffix} BCOMP",
            "@LINK_PAST BCOMP",
            f"@PREVERBAL {head}",
            f"@ADVERB {head}",
            f"@BE_{group} BCOMP",
            f"@BE_{group} @NEG BCOMP",
            f"@HAVE_{group} PERFECT",
            f"@HAVE_{group} @NEG PERFECT",
            f"@DO_{group} BARE",
            f"@DO_{group} @NEG BARE",
            "@MODAL BARE",
            "@MODAL @NEG BARE",
            f"{head} @COORD {head}",
        )
        add(
            "QUESTION",
            f"@BE_{group} {subject} BCOMP",
            f"@BE_{group} {subject}",
            f"@HAVE_{group} {subject} PERFECT",
            f"@DO_{group} {subject} BARE",
            f"@MODAL {subject} BARE",
        )
    for noun, agreement in (("NP_SG", "third"), ("NP_PL", "plural")):
        add(noun, f"{noun} @REL_SUBJECT PRED_{agreement}", f"{noun} @REL_OBJECT GAP_CLAUSE")
    add("NP_SG", "@GENITIVE SINGULAR", "@ECHO SINGULAR", "@ECHO MASS")
    add("NP_PL", "@ECHO PLURAL")
    add("NP_PL", "@GENITIVE PLURAL", "@DET_ANY @PL_NAME")
    add("NP_SG", "@ELLIPTIC_SG")
    add("NP_PL", "@ELLIPTIC_PL")
    add("OBJECT", "PROGRESSIVE")
    add("TAIL", "@ADVERB OBJECT TAIL")
    typed_subjects(rules)
    bind_reflexives(rules)
    return dict(rules)


REFLEXIVE_KINDS = {
    "himself": Nominal.MALE | Nominal.ANIMAL,
    "herself": Nominal.FEMALE | Nominal.ANIMAL,
    "itself": NONPERSON,
}


def typed_subjects(rules: dict[str, list[Rule]]) -> None:
    raw_rules = {name: rules[name][:] for name in ("NP_SG", "SINGULAR", "PRED_third")}
    for nominal, kind in REFERENT_KINDS.items():
        nominal_symbols = {
            head: f"{head}_{nominal}"
            for head in ("NP_SG", "SINGULAR", "PRED_third", "@NAME", "@N_SG", "@SUBJ_third")
        }
        for head, alternatives in raw_rules.items():
            typed = nominal_symbols[head]
            rules[typed] = [
                tuple(nominal_symbols.get(symbol, symbol) for symbol in rhs)
                for rhs in alternatives
                if "MASS" not in rhs or kind in (INANIMATE, OPEN)
            ]
        rules[f"SUBJ_third_{nominal}"] = [
            (nominal_symbols["@SUBJ_third"],),
            (nominal_symbols["NP_SG"],),
        ]
    for head in ("SIMPLE", "QUESTION"):
        rules[head] = [
            tuple(
                f"{symbol}_{nominal}"
                if nominal and symbol in {"SUBJ_third", "PRED_third"}
                else symbol
                for symbol in rhs
            )
            for rhs in rules[head]
            for nominal in (REFERENT_KINDS if "SUBJ_third" in rhs else ("",))
        ]


def bind_reflexives(rules: dict[str, list[Rule]]) -> None:
    inherited = (
        "OBJECT",
        "PP",
        "LOC_PP",
        "TAIL",
        "BCOMP",
        "BARE",
        "INFINITIVE",
        "PROGRESSIVE",
        "PARTICIPLE",
        "PERFECT",
    )
    binders = ("first", "third", "plural", *(f"third_{nominal}" for nominal in REFERENT_KINDS))
    for group in binders:
        renamed = {head: f"{head}_BOUND_{group}" for head in inherited}
        for head, new_head in renamed.items():
            rules[new_head] = [
                tuple(renamed.get(symbol, symbol) for symbol in rhs) for rhs in rules[head]
            ]
        if group.startswith("third_"):
            kind = REFERENT_KINDS[group.removeprefix("third_")]
            rules[renamed["OBJECT"]].extend(
                (f"@REFLEXIVE_{reflexive}",)
                for reflexive, required in REFLEXIVE_KINDS.items()
                if overlaps(kind, required)
            )
        else:
            rules[renamed["OBJECT"]].append((f"@REFLEXIVE_{group}",))
        predicate = f"PRED_{group}"
        rules[predicate] = [
            tuple(renamed.get(symbol, symbol) for symbol in rhs) for rhs in rules[predicate]
        ]
        subject = f"SUBJ_{group}"
        rules["QUESTION"] = [
            tuple(renamed.get(symbol, symbol) for symbol in rhs) if subject in rhs else rhs
            for rhs in rules["QUESTION"]
        ]


def add_existentials(add: Callable[..., None]) -> None:
    add("EXIST_STATE", "", "PROGRESSIVE", "PARTICIPLE", "LOC_PP", "@ADJ", "INFINITIVE")
    add("EXIST_HEAD_SG", "@WEAK_SG SINGULAR", "MASS", "@WEAK_MASS MASS")
    add("EXIST_HEAD_PL", "PLURAL", "@WEAK_PL PLURAL", "MEASURE PLURAL")
    add(
        "MEASURE",
        "@COMPARATIVE @THAN @CARD_PL",
        "@AT @BOUND @CARD_PL",
        "LOTS",
    )
    add("LOTS", "@WEAK_SG @LOT @OF", "@QUANTIFIER @OF")
    for number, group in (("SG", "third"), ("PL", "plural")):
        associate = f"EXIST_ASSOC_{number}"
        lower = f"EXIST_LOWER_{number}"
        raising = f"EXIST_RAISING_{number}"
        bare = f"EXIST_BARE_{number}"
        part = f"EXIST_PART_{number}"
        add(associate, f"EXIST_HEAD_{number}", f"{associate} PP")
        add(lower, f"{associate} EXIST_STATE")
        add(bare, f"@BE_BASE {lower}", f"@RAISE_BASE {raising}")
        add(part, f"@BE_PART {lower}", f"@RAISE_PART {raising}")
        add(raising, f"@TO {bare}", f"@TURN_OUT @TO {bare}")
        finite = "SG" if group == "third" else "BASE"
        add(
            "SIMPLE",
            f"@THERE @BE_{group} {lower}",
            f"@THERE @BE_{group} @NEG {lower}",
            f"@THERE @RAISE_{finite} {raising}",
            f"@THERE @RAISE_PAST {raising}",
            f"@THERE @MODAL {bare}",
            f"@THERE @MODAL @NEG {bare}",
            f"@THERE @HAVE_{group} {part}",
            f"@THERE @HAVE_{group} @NEG {part}",
            f"@THERE @BE_{group} @EXIST_RAISING_ADJ {raising}",
            f"@THERE @BE_{group} @NEG @EXIST_RAISING_ADJ {raising}",
        )
        add("RAISED_EXIST", f"@THERE @TO {bare}")
    add("BARE", "@RAISE_OBJ_BASE RAISED_EXIST")
    add("PROGRESSIVE", "@RAISE_OBJ_ING RAISED_EXIST")
    add("PARTICIPLE", "@RAISE_OBJ_PART RAISED_EXIST")
    for group in AGREEMENT:
        finite = "SG" if group == "third" else "BASE"
        add(f"PRED_{group}", f"@RAISE_OBJ_{finite} RAISED_EXIST", "@RAISE_OBJ_PAST RAISED_EXIST")
