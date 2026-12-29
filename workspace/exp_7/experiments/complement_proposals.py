from collections.abc import Callable

from .extensions import EXTRACTIONS, FORMS, SCOPES, Rules, object_control, subject_control

FINITE_SCOPES = ("plain", "npi")
BE = {
    "first": ("am", "was"),
    "sg": ("is", "was"),
    "pl": ("are", "were"),
}
LEXICAL_HAVE = dict(base="have", sg="has", past="had", part="had", ing="having")
GET = dict(base="get", sg="gets", past="got", part="gotten", ing="getting")


def trim_being(r: Rules) -> None:
    for scope in SCOPES:
        for extraction in EXTRACTIONS:
            head = f"VP_ing_{scope}{extraction}"
            if head in r.productions:
                r.productions[head] = [
                    rhs for rhs in r.productions[head] if not rhs or rhs[0] != "being"
                ]


def lexical_have(r: Rules) -> None:
    for form, surface in LEXICAL_HAVE.items():
        r.lexicon[f"VT_{form}"].add(surface)


def base_complement(r: Rules, scope: str, form: str, *rhs: str, extraction: str = "") -> None:
    r.add(f"VP_{form}_{scope}{extraction}", *rhs)
    lexical = f"LEXICAL_BASE_{scope}{extraction}"
    if form == "base" and lexical in r.productions:
        r.add(lexical, *rhs)


def have_to(r: Rules) -> None:
    r.infinitives()
    for scope in SCOPES:
        for form, surface in LEXICAL_HAVE.items():
            base_complement(r, scope, form, surface, f"INFINITIVE_{scope}")


def used_to(r: Rules) -> None:
    r.infinitives()
    for scope in SCOPES:
        r.add(f"VP_past_{scope}", "used", f"INFINITIVE_{scope}")
    for person in BE:
        r.add("QUESTION", "did", f"QUESTION_SUBJECT_{person}", "use", "INFINITIVE_npi")
        for scope in FINITE_SCOPES:
            r.add(
                f"PREDICATE_{person}_{scope}",
                "did",
                "not",
                "use",
                "INFINITIVE_npi",
            )


def ought_to(r: Rules) -> None:
    r.infinitives()
    for scope in FINITE_SCOPES:
        r.add(f"MODAL_PREDICATE_{scope}", "ought", f"INFINITIVE_{scope}")
        r.add(f"MODAL_PREDICATE_{scope}", "ought", "not", "INFINITIVE_npi")
    for person in BE:
        r.add("QUESTION", "ought", f"QUESTION_SUBJECT_{person}", "INFINITIVE_npi")


def get_passive(r: Rules) -> None:
    for scope in SCOPES:
        for form, surface in GET.items():
            base_complement(r, scope, form, surface, "PASSIVE")


def lexical_resultative(r: Rules) -> None:
    r.verb_class("RESULT", ("make",))
    for form, word in GET.items():
        r.lexicon[f"RESULT_{form}"].add(word)
    for scope in SCOPES:
        for form in FORMS:
            base_complement(r, scope, form, f"@RESULT_{form}", f"OBJECT_{scope}", "@ADJ")


REFLEXIVES = {
    "i": ("base", "myself"),
    "he": ("sg", "himself"),
    "she": ("sg", "herself"),
    "it": ("sg", "itself"),
    "we": ("base", "ourselves"),
    "they": ("base", "themselves"),
    "you": ("base", "yourself"),
}


def reflexive_frame(r: Rules, verb: str, *following: str) -> None:
    for scope in FINITE_SCOPES:
        for subject, (present, reflexive) in REFLEXIVES.items():
            for form in (present, "past"):
                r.add(f"CLAUSE_{scope}", subject, f"@{verb}_{form}", reflexive, *following)


def reflexive_resultative(r: Rules) -> None:
    r.verb_class("REFLEXIVE_RESULT", ("wipe", "wash"))
    r.lexicon["ADJ"].add("dry")
    reflexive_frame(r, "REFLEXIVE_RESULT", "@ADJ")


def local_reflexives(r: Rules) -> None:
    reflexive_frame(r, "VT")


def reciprocals(r: Rules) -> None:
    for scope in FINITE_SCOPES:
        for form in ("base", "past"):
            r.add(f"PREDICATE_pl_{scope}", f"@VT_{form}", "each", "other")
        r.add(f"PREDICATE_pl_{scope}", "@MODAL", "@VT_base", "each", "other")


def small_clauses(r: Rules) -> None:
    r.verb_class("SMALL_CLAUSE", ("find", "consider"))
    for scope in SCOPES:
        for form in FORMS:
            base_complement(r, scope, form, f"@SMALL_CLAUSE_{form}", f"OBJECT_{scope}", "@ADJ")


def perception_gerunds(r: Rules) -> None:
    r.verb_class("PERCEPTION", ("see", "hear", "watch"))
    for scope in SCOPES:
        for form in FORMS:
            base_complement(
                r, scope, form, f"@PERCEPTION_{form}", f"OBJECT_{scope}", f"VP_ing_{scope}"
            )


def verbal_gerunds(r: Rules) -> None:
    r.verb_class("GERUND", ("enjoy", "avoid", "finish"))
    for scope in SCOPES:
        for form in FORMS:
            base_complement(r, scope, form, f"@GERUND_{form}", f"VP_ing_{scope}")


def prepositional_gerunds(r: Rules) -> None:
    for scope in SCOPES:
        r.add(f"PP_{scope}", "without", "VP_ing_npi")
        r.add(f"PP_{scope}", "after", f"VP_ing_{scope}")
        r.add(f"PP_{scope}", "by", f"VP_ing_{scope}")


def gerund_subjects(r: Rules) -> None:
    r.lexicon["ADJ"].update(("useful", "difficult"))
    r.add("SUBJECT_sg", "VP_ing_plain")


def infinitival_subjects(r: Rules) -> None:
    r.infinitives()
    r.add("SUBJECT_sg", "INFINITIVE_plain")


def infinitival_questions(r: Rules) -> None:
    r.infinitives()
    r.infinitives("_gap")
    r.add("INTERROGATIVE", "WH_PHRASE", "INFINITIVE_npi_gap")
    r.add("INTERROGATIVE", "whether", "INFINITIVE_npi")
    r.add("INTERROGATIVE", "@WH_ADVERB", "INFINITIVE_npi")


def tough(r: Rules) -> None:
    r.lexicon["TOUGH_ADJ"] = {"easy", "hard", "difficult"}
    r.lexicon["ADJ"].update(r.lexicon["TOUGH_ADJ"])
    r.infinitives()
    r.infinitives("_gap")
    for scope in SCOPES:
        r.add(f"BE_COMPLEMENT_{scope}", "@TOUGH_ADJ", f"INFINITIVE_{scope}_gap")
    for scope in FINITE_SCOPES:
        for auxiliary in ("is", "was"):
            r.add(f"CLAUSE_{scope}", "it", auxiliary, "@TOUGH_ADJ", f"INFINITIVE_{scope}")


def control_projection(r: Rules, verb: str, takes_object: bool) -> None:
    for extraction in ("", "_gap"):
        r.infinitives(extraction)
        for scope in SCOPES:
            objects = (f"OBJECT_{scope}",) if takes_object else ()
            for form in FORMS:
                base_complement(
                    r,
                    scope,
                    form,
                    f"@{verb}_{form}",
                    *objects,
                    f"INFINITIVE_{scope}{extraction}",
                    extraction=extraction,
                )


def extract_object_control(r: Rules) -> None:
    object_control(r)
    control_projection(r, "OBJECT_TO", True)


def extract_control(r: Rules) -> None:
    extract_object_control(r)
    subject_control(r)
    control_projection(r, "SUBJECT_TO", False)


COMPLEMENT_PROPOSALS: dict[str, Callable[[Rules], None]] = {
    "trim_being": trim_being,
    "lexical_have": lexical_have,
    "have_to": have_to,
    "used_to": used_to,
    "ought_to": ought_to,
    "get_passive": get_passive,
    "lexical_resultative": lexical_resultative,
    "reflexive_resultative": reflexive_resultative,
    "local_reflexives": local_reflexives,
    "reciprocals": reciprocals,
    "small_clauses": small_clauses,
    "perception_gerunds": perception_gerunds,
    "verbal_gerunds": verbal_gerunds,
    "prepositional_gerunds": prepositional_gerunds,
    "gerund_subjects": gerund_subjects,
    "infinitival_subjects": infinitival_subjects,
    "infinitival_questions": infinitival_questions,
    "tough": tough,
    "extract_object_control": extract_object_control,
    "extract_control": extract_control,
}
