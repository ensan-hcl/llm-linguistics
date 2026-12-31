from collections import defaultdict
from collections.abc import Callable

from llm_linguistics.chart import Rule

from .frames import PASSIVE_MARKERS
from .movement import EN_OPERATOR, EN_THEME, Site
from .nominal import INANIMATE, NONPERSON, OPEN, REFERENT_KINDS, Nominal, overlaps
from .polarity import project_english_polarity
from .xbar import Projection, Side, add_projection

AGREEMENT = ("first", "third", "plural")


LEXICAL_COMPLEMENTS = {
    "ACTIVE": "TAIL",
    "MAKE": "MAKE_COMPLEMENT",
    "OPTIONAL_CONTROL": "OPTIONAL_CONTROL_COMPLEMENT",
    "REQUIRED_CONTROL": "REQUIRED_CONTROL_COMPLEMENT",
    "DO_ACTION": "DO_TAIL",
    "OBJECTLESS": "AFTER_OBJECT",
    "CONTROL": "CONTROLLED_ACTION",
    "TRANSITIVE": "OBJECT_TAIL",
    "POSSESS": "POSSESS_TAIL",
    "DOUBLE": "DOUBLE_TAIL",
    "RESULT": "RESULT_TAIL",
    "PERCEIVE": "SCENE",
    "CONTENT": "CONTENT",
    "POLAR": "POLAR_CONTENT",
    "RAISE_OUT": "@OUT INFINITIVE",
    "RAISE_IT": "RAISED_EVALUATION",
}


NONFINITE_FORMS = (
    ("BARE", "GAP_BARE", "BASE"),
    ("PARTICIPLE", "GAP_PART", "PART"),
    ("PROGRESSIVE", "GAP_PROGRESSIVE", "ING"),
)
GAP_COMPLEMENTS = {
    "OPEN": "OBJECT_COPY_TAIL",
    "OBJECT_CONTROL_GAP": "OBJECT_CONTROL_GAP_COMPLEMENT",
    "CONTROL_INFINITIVE": "@TO GAP_BARE",
    "V": "STRANDED",
    "MOTION_GAP": "PATH_COPY_TAIL",
    "LOCATIVE_GAP": "PLACEMENT_COPY_TAIL",
    "BRIDGE": "GAP_CONTENT",
    "BRIDGE_OUT": "@OUT GAP_CONTENT",
}


def lexical_projections(forms: tuple[str, ...], complements: dict[str, str]) -> tuple[str, ...]:
    return tuple(
        f"@{lexical_kind}_{form} {complement}"
        for form in forms
        for lexical_kind, complement in complements.items()
    )


def build_rules(*, polarity: bool = False) -> dict[str, list[Rule]]:
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(head: str, *alternatives: str) -> None:
        rules[head].extend(tuple(alt.split()) for alt in alternatives)

    wh_object = EN_OPERATOR.merge(
        rules,
        Site.UPPER,
        "QUESTION_OBJECT",
        ("@WH_GAP",),
        ("@WHDET", "SINGULAR"),
        ("@WHDET", "PLURAL"),
    )
    wh_subject_sg = EN_OPERATOR.merge(
        rules,
        Site.UPPER,
        "QUESTION_SUBJECT_SG",
        ("@WH_SUBJECT",),
        ("@WHDET", "SINGULAR"),
    )
    wh_subject_pl = EN_OPERATOR.merge(
        rules,
        Site.UPPER,
        "QUESTION_SUBJECT_PL",
        ("@WH_SUBJECT",),
        ("@WHDET", "PLURAL"),
    )
    relative_subject = EN_OPERATOR.merge(rules, Site.UPPER, "RELATIVE_SUBJECT", ("@REL_SUBJECT",))
    relative_object = EN_OPERATOR.merge(rules, Site.UPPER, "RELATIVE_OBJECT", ("@REL_OBJECT",))
    subject_copy = EN_OPERATOR.merge(rules, Site.LOWER, "SUBJECT")
    object_copy = EN_OPERATOR.merge(rules, Site.LOWER, "OBJECT")
    oblique_copy = EN_OPERATOR.merge(rules, Site.LOWER, "OBLIQUE")
    path_copy = EN_OPERATOR.merge(rules, Site.LOWER, "PATH")
    theme_copy = EN_THEME.merge(rules, Site.LOWER, "THEME")
    theme_oblique = EN_THEME.merge(rules, Site.LOWER, "OBLIQUE_THEME")

    add(
        "ROOT",
        "CLAUSE",
        "QUESTION",
        "COMMAND",
        "CLEFT",
        "@CLAUSE_ADVERB ROOT",
        "@FRONT_NEG QUESTION",
    )
    add(
        "CLAUSE",
        "SIMPLE",
        "CLAUSE @COORD SIMPLE",
        "PP @COMMA SIMPLE",
        "CLOSED_ADJUNCT @COMMA SIMPLE",
        "@ADJUNCTION_C CLAUSE @COMMA SIMPLE",
    )
    add_existentials(add)
    add(
        "QUESTION",
        "@WH_ADJUNCT QUESTION",
        f"{wh_object} INV_GAP",
    )
    add("INV_GAP", "INV_GAP @COORD GAP_CLAUSE")
    for gapped in dict.fromkeys(gap for _, gap in AUXILIARY_PREDICATES.values()):
        inversion = f"INV_{gapped}"
        add("INV_GAP", inversion)
        for agreement in AGREEMENT:
            add(inversion, f"{inversion} @COORD SUBJ_{agreement} {gapped}")
    add(
        "QUESTION",
        f"{wh_subject_sg} {subject_copy} PRED_third",
        f"{wh_subject_pl} {subject_copy} PRED_plural",
    )
    add("COMMAND", "BARE", "@DO_plural @NEG BARE", "@DO_plural BARE")
    add("DO_TAIL", "DO_NP AFTER_OBJECT", "END_ADVERBS")
    add("DO_NP", "ACTION_NOMINAL", "@ACTION_PRONOUN", "@INDEFINITE")
    for determiner in ("@DET_ANY", "@DET_SG", "@DET_PL", "@DEFINITENESS_PL", "@GENITIVE"):
        add("DO_NP", f"{determiner} ACTION_NOMINAL")
    add("ACTION_NOMINAL", "@ACTION_NOUN", "@ADJ ACTION_NOMINAL")
    add_projection(
        rules,
        Projection("A_BAR_ATTR", "ATTRIBUTIVE_PROPERTY"),
        heads=(("@ADJ", ()),),
        before=(("@ADVERB",), ("@EVALUATIVE_DEGREE",)),
    )
    for nominal_head, lexical_head in (("SINGULAR", "SG"), ("PLURAL", "PL"), ("MASS", "MASS")):
        noun = f"@N_{lexical_head}"
        maximum = {"SG": "NP_SG", "PL": "NP_PL", "MASS": "NP_SG"}[lexical_head]
        specifiers = {
            "SG": (("@DET_SG",), ("@DET_ANY",)),
            "PL": (
                (),
                ("@DET_PL",),
                ("@CARD_PL",),
                ("@DET_ANY",),
                ("@DET_ANY", "@CARD_PL"),
                ("@DEFINITENESS_PL",),
                ("@DET_ANY", "@MOST"),
                ("@DEM_PL", "@CARD_PL"),
                ("MEASURE",),
            ),
            "MASS": ((), ("@DET_ANY",), ("@DEFINITENESS_PL",), ("LOTS",)),
        }
        modifiers = (("ATTRIBUTIVE_PROPERTY",), ("@ATTRIBUTIVE",), ("@V_ING",), ("@V_PART",))
        if nominal_head != "MASS":
            modifiers += (("@MOST", "@ADJ"),)
        projection = Projection(nominal_head, maximum)
        add_projection(
            rules,
            projection,
            heads=((noun, ()),),
            specifiers=specifiers[lexical_head],
            before=modifiers,
        )
        add(nominal_head, f"@COMPOUND_MODIFIER {noun}")
    add(
        "NP_SG",
        "@NAME",
        "@INDEFINITE",
        "NP_SG PP",
    )
    add(
        "NP_PL",
        "@ALL NP_PL",
        "NP_PL PP",
    )
    for bar in ("SINGULAR", "PLURAL", "MASS"):
        rules[bar].append(Projection(bar, "").adjunct("PP", side=Side.AFTER))
    add("MEASURE", "@AS @MANY", "@AT @BOUND @AS @MANY", "@A @FEW", "@APPROX @AS @MANY")
    add("SUBJ_first", "@SUBJ_first")
    add("SUBJ_third", "@SUBJ_third", "NP_SG", "CLAUSAL_SUBJECT")
    add("CLAUSAL_SUBJECT", "NOMINAL_CLAUSE", "PROGRESSIVE", "INFINITIVE")
    add(
        "NOMINAL_CLAUSE",
        "@GENITIVE PROGRESSIVE",
        "@DET_ANY @GENITIVE PROGRESSIVE",
        "@DET_SG @GENITIVE PROGRESSIVE",
        "@DET_PL @GENITIVE PROGRESSIVE",
    )
    add("SUBJ_plural", "@SUBJ_plural", "NP_PL", "CONJ_NP @COORD CONJ_NP")
    add("CONJ_NP", "NP_SG", "NP_PL", "@SUBJ_first", "@SUBJ_third", "@SUBJ_plural")
    add(
        "CORRELATIVE",
        "@NEG @CORRELATIVE_FOCUS CONJ_NP @CORRELATIVE_END @FOCUS_ADD",
        "@EITHER CONJ_NP @COORD_OR",
        "@NEITHER CONJ_NP @COORD_NOR",
    )
    add("SUBJ_plural", "@BOTH CONJ_NP @COORD_AND CONJ_NP")
    for group in AGREEMENT:
        subject = f"SUBJ_{group}"
        add(subject, f"CORRELATIVE {subject}")
    add("NP_PL", "LOTS @DET_ANY PLURAL", "LOTS @DET_PL PLURAL")
    add("NP_SG", "LOTS @DET_ANY MASS", "LOTS @GENITIVE MASS")
    add("NOMINAL_CLAUSE", "LOTS NOMINAL_CLAUSE")
    add("NP_PL", "LOTS @GENITIVE PLURAL")
    add("OBJECT", "NP_SG", "NP_PL", "@OBJ", "OBJECT PP", "OBJECT @COORD OBJECT")
    add_projection(
        rules,
        Projection("P_BAR", "PP"),
        heads=(("@PREP", ("OBJECT",)), ("@PREP", ("@BARE_PLACE",)), ("@BY", ("@TRANSPORT",))),
    )
    add_projection(
        rules,
        Projection("P_BAR_LOC", "LOC_PP"),
        heads=(("@LOC", ("OBJECT",)), ("@LOC", ("@BARE_PLACE",))),
    )
    add("END_ADVERBS", "@ADVERB", "@ADVERB END_ADVERBS", "@DEGREE")
    add(
        "AFTER_OBJECT",
        "",
        "PP AFTER_OBJECT",
        "END_ADVERBS",
        "@TIME @TIME_UNIT AFTER_OBJECT",
        "@ADJUNCTION_C CLAUSE",
        "INFINITIVE",
    )
    add("TAIL", "AFTER_OBJECT", "@TIME @TIME_UNIT TAIL")
    add(
        "MAKE_COMPLEMENT",
        "LOCAL_CONTROL_BARE",
        "OBJECT MAKE_ADJUNCTS",
        "OBJECT MAKE_THEME MAKE_ADJUNCTS",
        "MADE_ARTIFACT INFINITIVE",
        "OBJECT PURPOSE_CLAUSE",
    )
    add("CREATED_THING", "@CREATION_NOUN", "@ADJ CREATED_THING")
    add("MADE_ARTIFACT", "@DET_ANY CREATED_THING", "@DET_SG CREATED_THING", "CREATED_THING")
    add("PURPOSE_CLAUSE", "@IN @ORDER INFINITIVE")
    add("MAKE_THEME", "NP_SG", "@OBJ", "@ATTESTED_PLURAL")
    add("MAKE_ADJUNCTS", "", "PP MAKE_ADJUNCTS", "END_ADVERBS")
    add("OPTIONAL_CONTROL_COMPLEMENT", "REQUIRED_CONTROL_COMPLEMENT", "INFINITIVE")
    add("REQUIRED_CONTROL_COMPLEMENT", "LOCAL_CONTROL_TO", "OBJECT MAKE_ADJUNCTS")
    add("CONTROLLED_ACTION", "OBJECT BARE", "NOMINAL_CLAUSE BARE")
    add("GERUNDIAL_CLAUSE", "LOCAL_CONTROL_ING", "NOMINAL_CLAUSE")
    add("GERUNDIAL_OBLIQUE", "@GERUND_PREPOSITION GERUNDIAL_CLAUSE")
    add("AFTER_OBJECT", "GERUNDIAL_OBLIQUE AFTER_OBJECT")
    add("CONTENT", "CLAUSE", "@DECLARATIVE_C CLAUSE", "EMBED", "OBJECT CONTENT")
    add("POLAR_CONTENT", "EMBED", "@POLAR_C CLAUSE", "OBJECT POLAR_CONTENT")
    add("OBJECT_TAIL", "OBJECT AFTER_OBJECT", "@ADVERB OBJECT_TAIL")
    add("TAIL", "OBJECT_TAIL")
    add(
        "DEGREE_PROPERTY",
        "@COMPARATIVE_ADJ",
        "@COMPARATIVE_ADJ @THAN STANDARD",
        "@DEGREE @ADJ",
        "@DEGREE @ADJ @THAN STANDARD",
        "@AS @ADJ @AS STANDARD",
    )
    add("STANDARD", "OBJECT", "@SUBJ_first", "@SUBJ_third", "@SUBJ_plural")
    for group in AGREEMENT:
        add("STANDARD", f"SUBJ_{group} @BE_{group}")
    add("BCOMP", "DEGREE_PROPERTY", "RESULT_DEGREE_CLAUSE")
    add("RESULT_DEGREE_CLAUSE", "@RESULT_DEGREE @ADJ @DECLARATIVE_C CLAUSE")
    add_projection(
        rules,
        Projection("A_BAR_PRED", "AP_PRED"),
        heads=(
            ("@ADJ", ()),
            ("@STATE_ADJ", ()),
            ("@TOUGH_ADJ", ("@TO", "GAP_BARE")),
            ("@RAISING_ADJ", ("INFINITIVE",)),
            ("@CONTROL_ADJ", ("INFINITIVE",)),
        ),
    )
    add("BCOMP", "AP_PRED", "OBJECT", "LOC_PP", "PROGRESSIVE", "PASSIVE_STATE")
    add(
        "EVALUATION",
        "@CLAUSAL_PROPERTY",
        "@EVALUATIVE_ADJ",
        "@DET_SG @EVALUATIVE_NOUN",
        "@TOUGH_ADJ",
    )
    add(
        "EVALUATION", "@NEG EVALUATION", "@EVALUATIVE_DEGREE EVALUATION", "@EVALUATIVE_WORTH @V_ING"
    )
    add(
        "EVALUATIVE_CLAUSE",
        "EVALUATION @DECLARATIVE_C CLAUSE",
        "EVALUATION INFINITIVE",
        "EVALUATION @FOR OBJECT INFINITIVE",
    )
    add("RAISED_EVALUATION", "@IT @TO @BE_BASE EVALUATIVE_CLAUSE", "@IT EVALUATIVE_CLAUSE")
    add("SIMPLE", "IT_COPULA IT_COMPLEMENT", "IT_COPULA @NEG IT_COMPLEMENT")
    add("QUESTION", "@BE_third @IT IT_COMPLEMENT", "@BE_third @CONTRACTED_NEG @IT IT_COMPLEMENT")
    add("IT_COMPLEMENT", "EVALUATIVE_CLAUSE", "@TOUGH_ADJ INFINITIVE", "TOUGH_NOMINAL INFINITIVE")
    add("SIMPLE", "@IT @BE_third PASSIVE_CONTENT", "@IT @BE_third @NEG PASSIVE_CONTENT")
    add("QUESTION", "@BE_third @IT PASSIVE_CONTENT")
    add(
        "PASSIVE_CONTENT",
        "@CONTENT_PART @DECLARATIVE_C CLAUSE",
        "@POLAR_PART EMBED",
        "@POLAR_PART @POLAR_C CLAUSE",
    )
    add(
        "PASSIVE_STATE",
        f"@PASSIVE_PART {theme_copy} AFTER_OBJECT",
        f"@DOUBLE_PART {theme_copy} OBJECT AFTER_OBJECT",
        f"@RESULT_PART {theme_copy} RESULT_STATE",
    )
    add("BCOMP", "PREPOSITIONAL_PASSIVE", "@THERE", "@THERE PROGRESSIVE")
    add("BCOMP", "TOUGH_NOMINAL @TO GAP_BARE")
    add("TOUGH_NOMINAL", "@DET_SG @TOUGH_NOMINAL_HEAD", "@TOUGH_ADJ @TOUGH_WORK")
    add(
        "GAP_ADJECTIVAL_COMPLEMENT",
        "@CONTROL_ADJ @TO GAP_BARE",
        "@PREVERBAL GAP_ADJECTIVAL_COMPLEMENT",
    )
    add("GAP_COPULAR_COMPLEMENT", "GAP_PROGRESSIVE", "GAP_ADJECTIVAL_COMPLEMENT")
    add("GAP_BARE", "@POSSESS_BASE OBJECT_COPY_TAIL", "@BE_BASE GAP_COPULAR_COMPLEMENT")
    add("GAP_PROGRESSIVE", "@BE_ING GAP_COPULAR_COMPLEMENT")
    add("GAP_PART", "@BE_PART GAP_COPULAR_COMPLEMENT")
    add("GAP_PART", "@POSSESS_PART OBJECT_COPY_TAIL")
    add(
        "PREPOSITIONAL_PASSIVE",
        f"@PASSIVE_PART @PREP {theme_oblique}",
        f"@PASSIVE_PART @PREP {theme_oblique} @BY OBJECT",
    )
    for marker in sorted(PASSIVE_MARKERS):
        phrase = f"@PASSIVE_PART_{marker} @PASSIVE_MARKER_{marker} {theme_oblique}"
        add("PREPOSITIONAL_PASSIVE", phrase, f"{phrase} @BY OBJECT")
    add("BCOMP", "@ADVERB BCOMP", "BCOMP PP", "BCOMP @ADVERB")
    passive_cores = {("PASSIVE_STATE",), ("PREPOSITIONAL_PASSIVE",)}
    for category, passive in (("FINITE_BCOMP", False), ("FINITE_PASSIVE", True)):
        rules[category] = [
            tuple(category if symbol == "BCOMP" else symbol for symbol in alternative)
            for alternative in rules["BCOMP"]
            if "BCOMP" in alternative or (alternative in passive_cores) == passive
        ]
    add("BARE", "@ADVERB BARE", "@BE_BASE BCOMP")
    add("BARE", "@HAVE_BASE PERFECT")
    add("POSSESS_TAIL", "OBJECT AFTER_OBJECT", "@ADVERB POSSESS_TAIL", "INFINITIVE")
    add("INFINITIVE", "@TO BARE")
    add("PROGRESSIVE", "@BE_ING BCOMP", "@PREVERBAL PROGRESSIVE")
    add("PARTICIPLE", "@BE_PART BCOMP", "@PREVERBAL PARTICIPLE")
    add("SCENE", "OBJECT PROGRESSIVE", "OBJECT PASSIVE_STATE")
    add("DOUBLE_TAIL", "OBJECT OBJECT AFTER_OBJECT")
    add("RESULT_TAIL", "OBJECT RESULT_STATE", "OBJECT @AS RESULT_STATE")
    add(
        "RESULT_STATE",
        "@ADJ AFTER_OBJECT",
        "@STATE_ADJ AFTER_OBJECT",
        "@ADVERB RESULT_STATE",
        "SINGULAR AFTER_OBJECT",
        "LOC_PP AFTER_OBJECT",
    )
    for predicate, _, form in NONFINITE_FORMS:
        add_verb_projection(rules, predicate, (form,), LEXICAL_COMPLEMENTS)
        for content in ("CONTENT", "POLAR_CONTENT"):
            add(predicate, f"@BRIDGE_OUT_{form} @OUT {content}")
    add("PERFECT", "PARTICIPLE", "@ADVERB PERFECT")
    add("EMBED", f"{wh_object} GAP_CLAUSE", "@WH_ADJUNCT SIMPLE")
    add(
        "EMBED",
        f"{wh_object} @TO GAP_BARE",
        "@WH_ADJUNCT INFINITIVE",
        "@INFINITIVAL_POLAR_C INFINITIVE",
    )
    for agreement in ("third", "plural"):
        wh_subject = wh_subject_sg if agreement == "third" else wh_subject_pl
        add("EMBED", f"{wh_subject} {subject_copy} PRED_{agreement}")
    add(
        "GAP_TAIL",
        "",
        "PP GAP_TAIL",
        "END_ADVERBS",
        "CLOSED_ADJUNCT",
    )
    add("OBJECT_COPY_TAIL", f"{object_copy} GAP_TAIL", "STRANDED")
    add("PATH_COPY_TAIL", f"{path_copy} MOTION_GAP_TAIL")
    add("PLACEMENT_COPY_TAIL", f"OBJECT @CHAIN_LOCATIVE_HEAD {oblique_copy}")
    add("CLOSED_ADJUNCT", "@ADJUNCT_C ADJUNCT_PROGRESSIVE", "@ADJUNCT_C CLAUSE")
    add("ADJUNCT_PROGRESSIVE", "@COMPLETE_PROGRESSIVE TAIL", "@V_ING OBJECT TAIL", "@V_ING PP TAIL")
    add("STRANDED", f"@PREP {oblique_copy}", "PP STRANDED", f"@PREP {oblique_copy} CLOSED_ADJUNCT")
    add("MOTION_GAP_TAIL", "", "LOC_PP MOTION_GAP_TAIL", "END_ADVERBS", "CLOSED_ADJUNCT")
    add("OBJECT_CONTROL_GAP_COMPLEMENT", "OBJECT @TO GAP_BARE")
    add("GAP_CONTENT", "GAP_CLAUSE", "@DECLARATIVE_C GAP_CLAUSE")
    for _, gapped, form in NONFINITE_FORMS:
        add(gapped, *lexical_projections((form,), GAP_COMPLEMENTS))
    for group in AGREEMENT:
        predicate = f"GAP_PRED_{group}"
        suffix = "SG" if group == "third" else "BASE"
        add("GAP_CLAUSE", f"SUBJ_{group} {predicate}")
        add("EMBED", f"{wh_object} {predicate}")
        add(
            predicate,
            *lexical_projections(
                (suffix, "PAST"), GAP_COMPLEMENTS | {"POSSESS": "OBJECT_COPY_TAIL"}
            ),
            f"@PREVERBAL {predicate}",
        )
    for group in AGREEMENT:
        subject = f"SUBJ_{group}"
        head = f"PRED_{group}"
        suffix = "SG" if group == "third" else "BASE"
        clause = Projection(head, "SIMPLE")
        rules[clause.phrase].extend(
            (clause.specifier(subject), clause.specifier("@FOCUS", subject))
        )
        add("EMBED", f"@WH {subject} @BE_{group}")
        add_verb_projection(rules, head, (suffix, "PAST"), LEXICAL_COMPLEMENTS | {"LINK": "BCOMP"})
        add(
            head,
            *(
                f"@BRIDGE_OUT_{form} @OUT {content}"
                for content in ("CONTENT", "POLAR_CONTENT")
                for form in (suffix, "PAST")
            ),
            f"@PREVERBAL {head}",
            f"@ADVERB {head}",
            f"{head} @COORD {head}",
        )
        add("QUESTION", f"@BE_{group} {subject}")
        add_auxiliary_patterns(add, group)
    for noun, agreement in (("NP_SG", "third"), ("NP_PL", "plural")):
        add(
            noun,
            f"{noun} {relative_subject} {subject_copy} PRED_{agreement}",
            f"{noun} {relative_object} GAP_CLAUSE",
        )
    add("NP_SG", "POSSESSIVE_DETERMINER SINGULAR", "@ECHO SINGULAR", "@ECHO MASS", "@NO @ONE")
    add("NP_PL", "@ECHO PLURAL")
    add(
        "POSSESSIVE_DETERMINER",
        "@GENITIVE",
        "@DET_ANY @GENITIVE",
        "@DET_SG @GENITIVE_SG",
        "@DET_PL @GENITIVE_PL",
        "@DEFINITENESS_PL @GENITIVE_PL",
    )
    add("NP_PL", "POSSESSIVE_DETERMINER PLURAL", "@DET_ANY @PL_NAME")
    add("NP_SG", "@ELLIPTIC_SG")
    add("NP_PL", "@ELLIPTIC_PL")
    add("OBJECT", "PROGRESSIVE")
    add("IT_COPULA", "@IT @BE_third")
    for binder in TYPED_BINDERS:
        agreement = binder.split("_", 1)[0]
        for reflexive in reflexive_forms(binder):
            add(
                "CLEFT",
                f"IT_COPULA {reflexive} {relative_object} SUBJ_{binder} GAP_PRED_{agreement}",
            )
    for binder in TYPED_BINDERS:
        controller = f"CONTROLLER_{binder}"
        add(controller, f"@OBJECT_BINDER_{binder}")
        if binder == "plural":
            add(controller, "NP_PL")
        elif binder.startswith("third_"):
            add(controller, f"NP_SG_{binder.removeprefix('third_')}")
        add("LOCAL_CONTROL_TO", f"{controller} INFINITIVE_BOUND_{binder}")
        add("LOCAL_CONTROL_BARE", f"{controller} BARE_BOUND_{binder}")
        add("LOCAL_CONTROL_ING", f"{controller} PROGRESSIVE_BOUND_{binder}")
    for binder in TYPED_BINDERS:
        add("ROOT", f"SUBJ_{binder} TAG_PRED_{binder} @QUESTION_TAG_{binder}")
    typed_subjects(rules)
    bind_reflexives(rules)
    add_finite_passives(rules)
    if polarity:
        project_english_polarity(rules)
    return dict(rules)


def add_finite_passives(rules: dict[str, list[Rule]]) -> None:
    for binder in TYPED_BINDERS:
        agreement = binder.partition("_")[0]
        upper = EN_THEME.merge(rules, Site.UPPER, binder.upper(), (f"SUBJ_{binder}",))
        auxiliary = f"@BE_{agreement}"
        verbal = f"FINITE_PASSIVE_BOUND_{binder}"
        rules["SIMPLE"].extend(
            (
                (upper, auxiliary, verbal),
                (upper, auxiliary, "@NEG", verbal),
                ("@FOCUS", upper, auxiliary, verbal),
                ("@FOCUS", upper, auxiliary, "@NEG", verbal),
            )
        )
        rules["QUESTION"].extend(
            ((auxiliary, upper, verbal), (auxiliary, "@CONTRACTED_NEG", upper, verbal))
        )
        echo, tag = f"@ECHO_BE_{agreement}", f"@QUESTION_TAG_{binder}"
        rules["ROOT"].extend(((upper, echo, verbal, tag), (upper, echo, "@NEG", verbal, tag)))


def add_verb_projection(
    rules: dict[str, list[Rule]], phrase: str, forms: tuple[str, ...], complements: dict[str, str]
) -> None:
    projection = Projection(f"V_BAR_{phrase}", phrase)
    add_projection(
        rules,
        projection,
        heads=tuple(
            (f"@{kind}_{form}", tuple(complement.split()))
            for form in forms
            for kind, complement in complements.items()
        ),
    )


REFLEXIVE_KINDS = {
    "himself": Nominal.MALE | Nominal.ANIMAL,
    "herself": Nominal.FEMALE | Nominal.ANIMAL,
    "itself": NONPERSON,
}


TYPED_BINDERS = ("first", "plural", *(f"third_{kind}" for kind in REFERENT_KINDS))
AUXILIARY_PREDICATES = {
    "BE": ("FINITE_BCOMP", "GAP_COPULAR_COMPLEMENT"),
    "DO": ("BARE", "GAP_BARE"),
    "HAVE": ("PERFECT", "GAP_PART"),
    "MODAL": ("BARE", "GAP_BARE"),
}


def reflexive_forms(binder: str) -> tuple[str, ...]:
    if not binder.startswith("third_"):
        return (f"@REFLEXIVE_{binder}",)
    kind = REFERENT_KINDS[binder.removeprefix("third_")]
    forms = [f"@REFLEXIVE_{word}" for word, need in REFLEXIVE_KINDS.items() if overlaps(kind, need)]
    if kind == Nominal.COLLECTIVE:
        forms.append("@REFLEXIVE_THEY")
    return tuple(forms)


def add_auxiliary_patterns(add: Callable[..., None], agreement: str) -> None:
    subject = f"SUBJ_{agreement}"
    for verb, (phrase, gapped) in AUXILIARY_PREDICATES.items():
        lexical_auxiliary = "MODAL" if verb == "MODAL" else f"{verb}_{agreement}"
        auxiliary = f"@{lexical_auxiliary}"
        add(
            f"TAG_PRED_{agreement}",
            f"@ECHO_{lexical_auxiliary} {phrase}",
            f"@ECHO_{lexical_auxiliary} @NEG {phrase}",
        )
        add(f"PRED_{agreement}", f"{auxiliary} {phrase}", f"{auxiliary} @NEG {phrase}")
        add(f"GAP_PRED_{agreement}", f"{auxiliary} {gapped}", f"{auxiliary} @NEG {gapped}")
        add(
            "QUESTION",
            f"{auxiliary} {subject} {phrase}",
            f"{auxiliary} @CONTRACTED_NEG {subject} {phrase}",
        )
        inversion = f"INV_{gapped}"
        add(
            inversion,
            f"{auxiliary} {subject} {gapped}",
            f"{auxiliary} @CONTRACTED_NEG {subject} {gapped}",
        )
        if verb == "BE":
            add(inversion, f"{auxiliary} {subject} @NEG GAP_ADJECTIVAL_COMPLEMENT")
        if verb in {"DO", "HAVE"}:
            add(inversion, f"{auxiliary} {subject} @NEG {gapped}")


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
                if ("MASS" not in rhs or kind in (INANIMATE, OPEN))
                and ("@INDEFINITE" not in rhs or kind == OPEN)
            ]
        rules[f"SUBJ_third_{nominal}"] = [
            (nominal_symbols["@SUBJ_third"],),
            (nominal_symbols["NP_SG"],),
            ("CORRELATIVE", f"SUBJ_third_{nominal}"),
        ]
    rules["SUBJ_third_unknown"].append(("CLAUSAL_SUBJECT",))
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
        "P_BAR",
        "LOC_PP",
        "P_BAR_LOC",
        "TAIL",
        "AFTER_OBJECT",
        "OBJECT_TAIL",
        "GERUNDIAL_CLAUSE",
        "GERUNDIAL_OBLIQUE",
        "CONTROLLED_ACTION",
        "OPTIONAL_CONTROL_COMPLEMENT",
        "REQUIRED_CONTROL_COMPLEMENT",
        "PASSIVE_STATE",
        "PREPOSITIONAL_PASSIVE",
        "DOUBLE_TAIL",
        "MAKE_COMPLEMENT",
        "PURPOSE_CLAUSE",
        "MAKE_THEME",
        "MAKE_ADJUNCTS",
        "RESULT_TAIL",
        "RESULT_STATE",
        "SCENE",
        "CONTENT",
        "POLAR_CONTENT",
        "POSSESS_TAIL",
        "BCOMP",
        "FINITE_BCOMP",
        "FINITE_PASSIVE",
        "AP_PRED",
        "A_BAR_PRED",
        "BARE",
        "INFINITIVE",
        "PROGRESSIVE",
        "PARTICIPLE",
        "PERFECT",
        "V_BAR_BARE",
        "V_BAR_PROGRESSIVE",
        "V_BAR_PARTICIPLE",
        "V_BAR_PRED_first",
        "V_BAR_PRED_third",
        "V_BAR_PRED_plural",
    )
    for group in ("third", *TYPED_BINDERS):
        renamed = {head: f"{head}_BOUND_{group}" for head in inherited}
        for head, new_head in renamed.items():
            rules[new_head] = [
                tuple(renamed.get(symbol, symbol) for symbol in rhs) for rhs in rules[head]
            ]
        rules[renamed["OBJECT"]].extend((reflexive,) for reflexive in reflexive_forms(group))
        rules[renamed["REQUIRED_CONTROL_COMPLEMENT"]].extend(
            (reflexive, renamed["INFINITIVE"]) for reflexive in reflexive_forms(group)
        )
        rules[renamed["MAKE_COMPLEMENT"]].extend(
            (reflexive, renamed["BARE"]) for reflexive in reflexive_forms(group)
        )
        rules[renamed["GERUNDIAL_CLAUSE"]].extend(
            (reflexive, renamed["PROGRESSIVE"]) for reflexive in reflexive_forms(group)
        )
        generic_tag = f"TAG_PRED_{group.partition('_')[0]}"
        rules[f"TAG_PRED_{group}"] = [
            tuple(renamed.get(symbol, symbol) for symbol in alternative)
            for alternative in rules[generic_tag]
        ]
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
    add("EXIST_STATE", "", "PROGRESSIVE", "PASSIVE_STATE", "LOC_PP", "@ADJ", "INFINITIVE")
    add(
        "EXIST_HEAD_SG",
        "@WEAK_SG SINGULAR",
        "MASS",
        "@WEAK_MASS MASS",
        "@EXIST_INDEFINITE",
        "@NO @ONE",
    )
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
        add(bare, f"@BE_BASE {lower}", f"@RAISE_BASE {raising}", f"@HAVE_BASE {part}")
        add(part, f"@BE_PART {lower}", f"@RAISE_PART {raising}")
        add(raising, f"@TO {bare}", f"@TURN_OUT @TO {bare}")
        finite = "SG" if group == "third" else "BASE"
        add(
            "SIMPLE",
            f"@THERE @BE_{group} {lower}",
            f"@THERE @BE_{group} @NEG {lower}",
            f"@THERE @RAISE_{finite} {raising}",
            f"@THERE @RAISE_PAST {raising}",
            f"@THERE @DO_{group} @RAISE_BASE {raising}",
            f"@THERE @DO_{group} @NEG @RAISE_BASE {raising}",
            f"@THERE @MODAL {bare}",
            f"@THERE @MODAL @NEG {bare}",
            f"@THERE @HAVE_{group} {part}",
            f"@THERE @HAVE_{group} @NEG {part}",
            f"@THERE @BE_{group} @EXIST_RAISING_ADJ {raising}",
            f"@THERE @BE_{group} @NEG @EXIST_RAISING_ADJ {raising}",
        )
        for auxiliary, complement in (
            (f"@BE_{group}", lower),
            ("@MODAL", bare),
            (f"@HAVE_{group}", part),
        ):
            add(
                "QUESTION",
                f"{auxiliary} @THERE {complement}",
                f"{auxiliary} @CONTRACTED_NEG @THERE {complement}",
                f"{auxiliary} @THERE @NEG {complement}",
            )
        add("RAISED_EXIST", f"@THERE @TO {bare}")
    add("BARE", "@RAISE_OBJ_BASE RAISED_EXIST")
    add("PROGRESSIVE", "@RAISE_OBJ_ING RAISED_EXIST")
    add("PARTICIPLE", "@RAISE_OBJ_PART RAISED_EXIST")
    for group in AGREEMENT:
        finite = "SG" if group == "third" else "BASE"
        add(f"PRED_{group}", f"@RAISE_OBJ_{finite} RAISED_EXIST", "@RAISE_OBJ_PAST RAISED_EXIST")
