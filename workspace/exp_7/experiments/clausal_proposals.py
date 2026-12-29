from collections.abc import Callable

from .extensions import EXTRACTIONS, FORMS, SCOPES, Rules

FINITE_SCOPES = ("plain", "npi")
AUXILIARIES = {
    "first": ("am", "was", "do", "have"),
    "sg": ("is", "was", "does", "has"),
    "pl": ("are", "were", "do", "have"),
}


def existential_layers(r: Rules) -> None:
    r.verb_class("RAISE", ("seem", "appear"))
    for number, perfect, do, present in (("sg", "has", "does", "sg"), ("pl", "have", "do", "base")):
        for scope in FINITE_SCOPES:
            complement = f"EXISTENTIAL_NP_{number}" + ("_npi" if scope == "npi" else "")
            r.add(f"CLAUSE_{scope}", "there", perfect, "been", complement)
            r.add(f"CLAUSE_{scope}", "there", "had", "been", complement)
            r.add(f"CLAUSE_{scope}", "there", f"@RAISE_{present}", "to", "be", complement)
            r.add(f"CLAUSE_{scope}", "there", "@RAISE_past", "to", "be", complement)
        npi = f"EXISTENTIAL_NP_{number}_npi"
        r.add("QUESTION", perfect, "there", "been", npi)
        r.add("QUESTION", do, "there", "@RAISE_base", "to", "be", npi)


def extraposition(r: Rules) -> None:
    r.lexicon["EXTRAPOSITION_ADJ"] = {"clear", "surprising", "obvious"}
    r.lexicon["ADJ"].update(r.lexicon["EXTRAPOSITION_ADJ"])
    for scope in FINITE_SCOPES:
        for auxiliary in ("is", "was"):
            r.add(f"CLAUSE_{scope}", "it", auxiliary, "@EXTRAPOSITION_ADJ", f"COMPLEMENT_{scope}")
            r.add(f"CLAUSE_{scope}", "it", auxiliary, "not", "@EXTRAPOSITION_ADJ", "COMPLEMENT_npi")


def negative_inversion(r: Rules) -> None:
    r.lexicon["FRONTED_NEGATIVE"] = {"never", "rarely", "seldom"}
    r.add("ROOT", "@FRONTED_NEGATIVE", "QUESTION")


def negative_adverbs(r: Rules) -> None:
    r.lexicon.setdefault("NEGATIVE_ADVERB", set()).add("never")
    for scope in SCOPES:
        for extraction in EXTRACTIONS:
            for form in FORMS:
                r.add(
                    f"VP_{form}_{scope}{extraction}",
                    "@NEGATIVE_ADVERB",
                    f"VP_{form}_npi{extraction}",
                )
    for scope in FINITE_SCOPES:
        for extraction in EXTRACTIONS:
            for person in AUXILIARIES:
                r.add(
                    f"CLAUSE_{scope}{extraction}",
                    f"SUBJECT_{person}",
                    "@NEGATIVE_ADVERB",
                    f"PREDICATE_{person}_npi{extraction}",
                )


def restrictive_adverbs(r: Rules) -> None:
    negative_adverbs(r)
    r.lexicon["NEGATIVE_ADVERB"].update(("hardly", "seldom"))


def neither(r: Rules) -> None:
    r.add("SUBJECT_sg_NEGATIVE", "neither", "NBAR_sg")
    r.add("SUBJECT_sg_NEGATIVE", "neither", "NP_sg", "nor", "NP_sg")
    r.add("NP_sg", "neither", "NBAR_sg")


def disjunction(r: Rules) -> None:
    for number in ("sg", "pl"):
        for left in ("NP_sg", "NP_pl"):
            r.add(f"SUBJECT_{number}", "either", left, "or", f"NP_{number}")
            r.add(f"SUBJECT_{number}", left, "or", f"NP_{number}")


def both(r: Rules) -> None:
    for left in ("NP_sg", "NP_pl"):
        for right in ("NP_sg", "NP_pl"):
            r.add("SUBJECT_pl", "both", left, "and", right)


def not_only(r: Rules) -> None:
    for number in ("sg", "pl"):
        for first in ("NP_sg", "NP_pl"):
            r.add(f"SUBJECT_{number}", "not", "only", first, "but", "also", f"NP_{number}")


def vp_coordination(r: Rules) -> None:
    # Coordination preserves the inflection selected by the governing subject or auxiliary.
    for scope in SCOPES:
        for form in FORMS:
            category = f"VP_{form}_{scope}"
            r.add(category, category, "and", category)
    for scope in FINITE_SCOPES:
        for person in AUXILIARIES:
            category = f"PREDICATE_{person}_{scope}"
            r.add(category, category, "and", category)


def shared_object(r: Rules) -> None:
    for form in FORMS:
        group = f"COORDINATED_TRANSITIVE_{form}"
        r.add(group, f"@VT_{form}", "and", f"@VT_{form}")
        for scope in SCOPES:
            r.add(f"VP_{form}_{scope}", group, f"OBJECT_{scope}")


def gapping(r: Rules) -> None:
    for person in AUXILIARIES:
        for form in ("sg" if person == "sg" else "base", "past"):
            r.add("GAPPING_HEAD", f"SUBJECT_{person}", f"@VT_{form}", "OBJECT_plain")
        r.add("GAPPING_REMAINDER", f"SUBJECT_{person}", "OBJECT_plain")
    r.add("ROOT", "GAPPING_HEAD", ",", "and", "GAPPING_REMAINDER")
    r.add("ROOT", "GAPPING_HEAD", "and", "GAPPING_REMAINDER")


def ellipsis(r: Rules) -> None:
    for person, auxiliaries in AUXILIARIES.items():
        for auxiliary in (*auxiliaries, "did", "had", "@MODAL"):
            r.add("ELLIPTICAL_CLAUSE", f"SUBJECT_{person}", auxiliary, "too")
    r.add("ROOT", "CLAUSE_plain", ",", "and", "ELLIPTICAL_CLAUSE")
    r.add("ROOT", "CLAUSE_plain", "and", "ELLIPTICAL_CLAUSE")


def tags(r: Rules) -> None:
    contracted = {
        "is": "isn't",
        "are": "aren't",
        "was": "wasn't",
        "were": "weren't",
        "has": "hasn't",
        "have": "haven't",
        "had": "hadn't",
    }
    for person, (be, past_be, _, have) in AUXILIARIES.items():
        pronoun = "i" if person == "first" else f"@SUBJ_{person}"
        for auxiliary, complement in (
            (be, "BE_COMPLEMENT_plain"),
            (past_be, "BE_COMPLEMENT_plain"),
            (have, "VP_part_plain"),
            ("had", "VP_part_plain"),
        ):
            negative = contracted.get(auxiliary)
            if negative is None:
                continue
            r.add(
                "ROOT",
                f"SUBJECT_{person}",
                auxiliary,
                complement,
                ",",
                negative,
                pronoun,
            )


def do_so(r: Rules) -> None:
    for form, word in (
        ("base", "do"),
        ("sg", "does"),
        ("past", "did"),
        ("part", "done"),
        ("ing", "doing"),
    ):
        for scope in SCOPES:
            r.add(f"VP_{form}_{scope}", word, "so")
            if form == "base" and f"LEXICAL_BASE_{scope}" in r.productions:
                r.add(f"LEXICAL_BASE_{scope}", word, "so")


CLAUSAL_PROPOSALS: dict[str, Callable[[Rules], None]] = {
    "existential_layers": existential_layers,
    "extraposition": extraposition,
    "negative_inversion": negative_inversion,
    "negative_adverbs": negative_adverbs,
    "restrictive_adverbs": restrictive_adverbs,
    "neither": neither,
    "disjunction": disjunction,
    "both": both,
    "not_only": not_only,
    "vp_coordination": vp_coordination,
    "shared_object": shared_object,
    "gapping": gapping,
    "ellipsis": ellipsis,
    "tags": tags,
    "do_so": do_so,
}
