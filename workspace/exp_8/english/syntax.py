from itertools import product
from pathlib import Path

from llm_linguistics.chart import Rule

from ..syntax import Syntax
from .lexicon import CONTRACTIONS, entries, verb_forms

NUMBER = ("sg", "pl")
FINITE = ("plain", "npi")
SCOPES = ("plain", "choice", "npi")
FORMS = ("base", "sg", "past", "part", "ing")
GAPS = ("", "_gap", "_subject_sg", "_subject_pl")
AGREEMENT = {
    "first": ("base", "do", "have", "am", "was"),
    "sg": ("sg", "does", "has", "is", "was"),
    "pl": ("base", "do", "have", "are", "were"),
}


def nominal_phrases(grammar: Syntax) -> None:
    for number in NUMBER:
        nominal = f"NBAR_{number}"
        grammar.modify(nominal, "@ADJ", before=True)
        grammar.modify(nominal, "PP_plain")
        grammar.modify(nominal, f"REL_{number}")
        grammar.modify(f"{nominal}_npi", f"REL_{number}_npi")
    for article, onset in (("a", "consonant"), ("an", "vowel")):
        grammar.expand("article", article=article, onset=onset)
        nominal = f"NBAR_sg_{onset}"
        grammar.add(nominal, f"@ADJ_{onset}", "NBAR_sg")
        grammar.modify(nominal, "PP_plain")
        grammar.modify(nominal, "REL_sg")
        grammar.modify(f"NBAR_sg_npi_{onset}", "REL_sg_npi")


def verb_stems(grammar: Syntax) -> None:
    for scope in SCOPES:
        embedded = "plain" if scope == "choice" else scope
        grammar.expand("complement_frame", scope=scope, embedded=embedded)
        for form, gap in product(FORMS, GAPS):
            phrase = f"VP_{form}_{scope}{gap}"
            grammar.modify(phrase, f"PP_{scope}")
            if scope == "npi":
                grammar.modify(phrase, "ever", before=True)

    # Do-support selects the lexical projection, before adding auxiliary chains.
    for scope, gap in product(FINITE, GAPS):
        phrase = f"VP_base_{scope}{gap}"
        lexical = f"LEXICAL_BASE_{scope}{gap}"
        for expansion in grammar.rules[phrase]:
            grammar.add(lexical, *(lexical if part == phrase else part for part in expansion))


def inflected_clauses(grammar: Syntax) -> None:
    def auxiliary_rule(
        head: str, auxiliary: str, complement: str, scope: str, gap: str, *interposed: str
    ) -> None:
        tail = f"AUX_TAIL_{complement}_{scope}{gap}"
        negative_complement = f"{complement}_npi{gap}"
        grammar.add(tail, f"{complement}_{scope}{gap}")
        grammar.add(tail, "not", negative_complement)
        grammar.project(head, (auxiliary,), (*interposed, tail))
        contracted = "@NEG_MODAL" if auxiliary == "@MODAL" else CONTRACTIONS.get(auxiliary)
        if contracted:
            grammar.project(head, (contracted,), (*interposed, negative_complement))

    for scope, gap in product(FINITE, GAPS):
        modal_scope = "choice" if scope == "plain" else scope
        auxiliary_rule(f"MODAL_PREDICATE_{scope}{gap}", "@MODAL", "VP_base", modal_scope, gap)

    for person, (present, do, have, be, past_be) in AGREEMENT.items():
        grammar.expand("finite_clause", person=person, present=present)
        question_subject = f"QUESTION_SUBJECT_{person}"
        grammar.add(question_subject, f"SUBJECT_{person}")
        auxiliaries = (
            (do, "LEXICAL_BASE"),
            ("did", "LEXICAL_BASE"),
            (have, "VP_part"),
            ("had", "VP_part"),
            (be, "BE_COMPLEMENT"),
            (past_be, "BE_COMPLEMENT"),
        )
        for scope, gap in product(FINITE, GAPS):
            head = f"PREDICATE_{person}_{scope}{gap}"
            for auxiliary, complement in auxiliaries:
                auxiliary_rule(head, auxiliary, complement, scope, gap)
        for gap in GAPS:
            for auxiliary, complement in (*auxiliaries, ("@MODAL", "VP_base")):
                auxiliary_rule(
                    f"QUESTION{gap}", auxiliary, complement, "npi", gap, question_subject
                )


def dependent_frames(grammar: Syntax) -> None:
    have, get, do = (verb_forms(lemma) for lemma in ("have", "get", "do"))
    for scope, form in product(SCOPES, FORMS):
        report = "COMPLEMENT_npi" if scope == "npi" else "COMPLEMENT_plain"
        projections = [f"VP_{form}_{scope}"]
        if scope in FINITE and form == "base":
            projections.append(f"LEXICAL_BASE_{scope}")
        for vp in projections:
            grammar.expand(
                "selected_frames",
                vp=vp,
                form=form,
                scope=scope,
                report=report,
                have=have[form],
                get=get[form],
                do=do[form],
            )
            grammar.expand("control", vp=vp, form=form, scope=scope)
        grammar.coordinate(projections[0], "and")

    for scope in SCOPES:
        for gap in ("", "_gap"):
            embedded = "choice" if scope == "plain" else scope
            grammar.add(f"BE_COMPLEMENT_{scope}{gap}", "@TO_ADJ", f"INFINITIVE_{embedded}{gap}")
        grammar.add(
            f"BE_COMPLEMENT_{scope}",
            "so",
            "@ADJ",
            "that",
            "CLAUSE_npi" if scope == "npi" else "CLAUSE_plain",
        )


def existentials(grammar: Syntax) -> None:
    for number in NUMBER:
        present, do, have, be, past_be = AGREEMENT[number]
        nominal = f"EXISTENTIAL_NP_{number}"
        npi = f"{nominal}_npi"
        for be_form in (be, past_be):
            negative = CONTRACTIONS[be_form]
            for finite, np in (("plain", nominal), ("npi", npi)):
                grammar.expand(
                    "existential_clauses",
                    finite=finite,
                    np=np,
                    npi=npi,
                    be=be_form,
                    contracted=negative,
                )
            grammar.add("QUESTION", be_form, "there", npi)
            grammar.add("QUESTION", be_form, "there", "not", npi)
            grammar.add("QUESTION", negative, "there", npi)
        for finite, np in (("plain", nominal), ("npi", npi)):
            grammar.expand("existential_layers", finite=finite, np=np, have=have, present=present)
        grammar.add("QUESTION", have, "there", "been", npi)
        grammar.add("QUESTION", do, "there", "@RAISE_base", "to", "be", npi)


def clause_extensions(grammar: Syntax) -> None:
    for be in ("is", "was"):
        grammar.expand("extraposition", be=be)
    reflexives = {
        "i": ("first", "myself"),
        "he": ("sg", "himself"),
        "she": ("sg", "herself"),
        "it": ("sg", "itself"),
        "we": ("pl", "ourselves"),
        "they": ("pl", "themselves"),
        "you": ("pl", "yourself"),
    }
    for subject, (person, reflexive) in reflexives.items():
        for form in (AGREEMENT[person][0], "past"):
            grammar.expand("reflexive", subject=subject, form=form, reflexive=reflexive)
    for person, (present, do, have, be, past_be) in AGREEMENT.items():
        subject = f"SUBJECT_{person}"
        question_subject = f"QUESTION_SUBJECT_{person}"
        grammar.expand("modal_extensions", person=person)
        grammar.add("QUESTION", "did", question_subject, "use", "INFINITIVE_npi")
        grammar.add("QUESTION", "ought", question_subject, "INFINITIVE_npi")
        for scope in FINITE:
            grammar.coordinate(f"PREDICATE_{person}_{scope}", "and")
        for form in (present, "past"):
            grammar.add("GAPPING_HEAD", subject, f"@VT_{form}", "OBJECT_plain")
        grammar.add("GAPPING_REMAINDER", subject, "OBJECT_plain")
        for auxiliary in (be, past_be, do, have, "did", "had", "@MODAL"):
            grammar.add("ELLIPTICAL_CLAUSE", subject, auxiliary, "too")
        for auxiliary in (be, past_be):
            grammar.add("REDUCED_COMPARATIVE", subject, auxiliary)
        for auxiliary, complement in (
            (be, "BE_COMPLEMENT_plain"),
            (past_be, "BE_COMPLEMENT_plain"),
            (have, "VP_part_plain"),
            ("had", "VP_part_plain"),
        ):
            if auxiliary in CONTRACTIONS:
                pronoun = "i" if person == "first" else f"@SUBJ_{person}"
                grammar.add(
                    "ROOT", subject, auxiliary, complement, ",", CONTRACTIONS[auxiliary], pronoun
                )


def compile_english() -> tuple[dict[str, list[Rule]], dict[str, set[str]]]:
    grammar = Syntax(
        Path(__file__).with_name("phrases.cfg"),
        head_final=False,
        number=NUMBER,
        other=NUMBER,
        person=tuple(AGREEMENT),
        scope=SCOPES,
        polar=("choice", "npi"),
        finite=FINITE,
        form=FORMS,
        gap=GAPS,
        nonempty=GAPS[1:],
        object_gap=GAPS[:2],
    )
    for schema in (
        "roots",
        "nominal",
        "relative",
        "relative_object",
        "scoped_phrase",
        "polar_objects",
        "declarative",
        "verb_frames",
        "embedded_progressive",
        "negative_subject",
        "question_subject",
    ):
        grammar.expand(schema)
    nominal_phrases(grammar)
    verb_stems(grammar)
    inflected_clauses(grammar)
    for schema in (
        "nonfinite_aux",
        "noun_extensions",
        "determiner_extensions",
        "subject_coordination",
        "restrictions",
        "negative_adverbs",
        "existential_nominals",
        "complement_extensions",
        "infinitives",
        "reciprocal",
        "distributive",
        "raising",
        "shared_object",
        "coordinated_verb",
        "quotation_and_time",
    ):
        grammar.expand(schema)
    dependent_frames(grammar)
    existentials(grammar)
    clause_extensions(grammar)
    return dict(grammar.rules), entries()
