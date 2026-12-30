from collections import defaultdict

from llm_linguistics.chart import Rule

AGREEMENT = ("first", "third", "plural")


def build_rules() -> dict[str, list[Rule]]:
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(head: str, *alternatives: str) -> None:
        rules[head].extend(tuple(alt.split()) for alt in alternatives)

    add("ROOT", "CLAUSE", "QUESTION", "COMMAND", "@CLAUSE_ADVERB ROOT")
    add("CLAUSE", "SIMPLE", "CLAUSE @COORD SIMPLE", "PP @COMMA SIMPLE")
    add("SIMPLE", "@THERE @BE_third NP_SG", "@THERE @BE_plural NP_PL")
    add(
        "SIMPLE",
        "@THERE @BE_third NP_SG EXISTENTIAL_STATE",
        "@THERE @BE_plural NP_PL EXISTENTIAL_STATE",
    )
    add("EXISTENTIAL_STATE", "PROGRESSIVE", "PARTICIPLE", "LOC_PP", "@ADJ")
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
    add("GAP_TAIL", "", "@PREP", "PP GAP_TAIL", "END_ADVERBS")
    add("GAP_BARE", "@V_BASE GAP_TAIL")
    add("GAP_PART", "@V_PART GAP_TAIL")
    add("GAP_PROGRESSIVE", "@V_ING GAP_TAIL")
    for group in AGREEMENT:
        predicate = f"GAP_PRED_{group}"
        suffix = "SG" if group == "third" else "BASE"
        add("GAP_CLAUSE", f"SUBJ_{group} {predicate}")
        add("EMBED", f"@WH_GAP {predicate}")
        add(
            predicate,
            f"@V_{suffix} GAP_TAIL",
            "@V_PAST GAP_TAIL",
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
    add("OBJECT", "PROGRESSIVE")
    add("TAIL", "@ADVERB OBJECT TAIL")
    bind_reflexives(rules)
    return dict(rules)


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
    for group in AGREEMENT:
        renamed = {head: f"{head}_BOUND_{group}" for head in inherited}
        for head, new_head in renamed.items():
            rules[new_head] = [
                tuple(renamed.get(symbol, symbol) for symbol in rhs) for rhs in rules[head]
            ]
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
