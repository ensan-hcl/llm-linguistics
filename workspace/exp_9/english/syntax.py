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
        grammar.expand("modal_extensions", person=person)
        grammar.expand(
            "agreement_extensions",
            person=person,
            present=present,
            do=do,
            have=have,
            be=be,
            past_be=past_be,
        )
        if person in NUMBER:
            for auxiliary in (be, past_be):
                for schema in ("existential_be", "negative_existential"):
                    grammar.expand(
                        schema, number=person, be=auxiliary, contracted=CONTRACTIONS[auxiliary]
                    )
            grammar.expand("existential_layers", number=person, do=do, have=have, present=present)
        for auxiliary, complement in (
            (be, "BE_COMPLEMENT_plain"),
            (past_be, "BE_COMPLEMENT_plain"),
            (have, "VP_part_plain"),
            ("had", "VP_part_plain"),
        ):
            if auxiliary in CONTRACTIONS:
                pronoun = "i" if person == "first" else f"@SUBJ_{person}"
                grammar.expand(
                    "tag",
                    person=person,
                    auxiliary=auxiliary,
                    complement=complement,
                    contracted=CONTRACTIONS[auxiliary],
                    pronoun=pronoun,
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
    grammar.expand_phase("early")
    for determiner, onset in (("a", "consonant"), ("an", "vowel")):
        grammar.expand("article", article=determiner, onset=onset)
    verb_stems(grammar)
    inflected_clauses(grammar)
    grammar.expand_phase("late")
    dependent_frames(grammar)
    clause_extensions(grammar)
    return dict(grammar.rules), entries()
