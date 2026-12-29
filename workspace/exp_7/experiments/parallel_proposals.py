from collections.abc import Callable

from .complement_proposals import BE, FINITE_SCOPES, base_complement
from .extensions import EXTRACTIONS, FORMS, SCOPES, Rules


def path_dependents(r: Rules) -> None:
    nouns = {"path", "road", "bridge", "hill"}
    r.lexicon["N_sg"].update(nouns)
    r.lexicon["N_pl"].update(noun + "s" for noun in nouns)
    r.lexicon.setdefault("N_sg_consonant", set()).update(nouns)
    r.lexicon["PATH_NOUN"] = nouns | {noun + "s" for noun in nouns}
    r.verb_class("PATH_VERB", ("walk", "run"))
    r.verb_class("VT", ("cross",))
    r.add("PATH_OBJECT", "the", "@PATH_NOUN")
    r.add("PATH_OBJECT", "this", "@PATH_NOUN")
    for scope in SCOPES:
        for form in FORMS:
            base_complement(r, scope, form, f"@PATH_VERB_{form}", "PATH_OBJECT")


def transfer_dependents(r: Rules) -> None:
    for role in ("VT", "DIT"):
        r.verb_class(role, ("hand",))
        for form, given, lent in (
            ("base", "give", "lend"),
            ("sg", "gives", "lends"),
            ("past", "gave", "lent"),
            ("part", "given", "lent"),
            ("ing", "giving", "lending"),
        ):
            r.lexicon[f"{role}_{form}"].update((given, lent))


def stative_perception(r: Rules) -> None:
    r.verb_class("VT", ("know", "recognize", "understand"))
    for form in ("past", "part"):
        r.lexicon[f"VT_{form}"].difference_update(("understanded",))
        r.lexicon[f"VT_{form}"].add("understood")
    r.verb_class("STATE_PERCEPTION", ("look", "sound", "feel"))
    for form in ("past", "part"):
        r.lexicon[f"STATE_PERCEPTION_{form}"].discard("feeled")
        r.lexicon[f"STATE_PERCEPTION_{form}"].add("felt")
    r.lexicon["ADJ"].update(("loud", "soft"))
    r.lexicon.setdefault("ADJ_consonant", set()).update(("loud", "soft"))
    for scope in SCOPES:
        for form in FORMS:
            base_complement(r, scope, form, f"@STATE_PERCEPTION_{form}", "@ADJ")


def locative_result(r: Rules) -> None:
    for form, put, place in (
        ("base", "put", "place"),
        ("sg", "puts", "places"),
        ("past", "put", "placed"),
        ("part", "put", "placed"),
        ("ing", "putting", "placing"),
    ):
        r.lexicon[f"PLACEMENT_{form}"] = {put, place}
    r.lexicon["PLACEMENT_PREP"] = {"in", "on", "under", "beside", "behind", "inside"}
    for scope in SCOPES:
        location = f"PLACEMENT_LOCATION_{scope}"
        r.add(location, "@PLACEMENT_PREP", f"OBJECT_{scope}")
        r.add(f"BE_COMPLEMENT_{scope}", "@PLACEMENT_part", location)
        r.add(f"BE_COMPLEMENT_{scope}_gap", "@PLACEMENT_part", "@PLACEMENT_PREP")
        for form in FORMS:
            base_complement(r, scope, form, f"@PLACEMENT_{form}", f"OBJECT_{scope}", location)
            base_complement(
                r,
                scope,
                form,
                f"@SMALL_CLAUSE_{form}",
                f"OBJECT_{scope}",
                "@PLACEMENT_part",
                location,
            )
            base_complement(r, scope, form, f"@PLACEMENT_{form}", location, extraction="_gap")
            base_complement(
                r,
                scope,
                form,
                f"@PLACEMENT_{form}",
                f"OBJECT_{scope}",
                "@PLACEMENT_PREP",
                extraction="_gap",
            )


def floating_quantities(r: Rules) -> None:
    r.lexicon["CARDINAL_PL"] = {"two", "three", "four", "five", "ten", "2", "3", "4", "5", "10"}
    r.lexicon["TIME_UNIT_PL"] = {"minutes", "hours", "days"}
    r.add("NP_sg", "one", "NBAR_sg")
    r.add("NP_pl", "@CARDINAL_PL", "NBAR_pl")
    r.add("DURATION", "one", "hour")
    r.add("DURATION", "@CARDINAL_PL", "@TIME_UNIT_PL")
    for scope in SCOPES:
        for form in FORMS:
            vp = f"VP_{form}_{scope}"
            r.add(vp, vp, "DURATION")
            if form == "base" and f"LEXICAL_BASE_{scope}" in r.productions:
                r.add(f"LEXICAL_BASE_{scope}", f"LEXICAL_BASE_{scope}", "DURATION")
    for scope in FINITE_SCOPES:
        for extraction in EXTRACTIONS:
            predicate = f"PREDICATE_pl_{scope}{extraction}"
            r.add(predicate, "each", predicate)


def direct_report(r: Rules) -> None:
    r.verb_class("QUOTER", ("say", "report"))
    for form, word in (
        ("base", "tell"),
        ("sg", "tells"),
        ("past", "told"),
        ("part", "told"),
        ("ing", "telling"),
    ):
        r.lexicon[f"TELL_{form}"] = {word}
    r.add("QUOTED_CLAUSE", "CLAUSE_plain")
    r.add("QUOTED_CLAUSE", "QUESTION")
    r.add("QUOTED_CLAUSE", "VP_base_plain")
    r.add("QUOTED_CLAUSE", "do", "not", "VP_base_npi")
    r.add("DIRECT_QUOTE", ",", '"', "QUOTED_CLAUSE", '"')
    for scope in SCOPES:
        complement = "COMPLEMENT_npi" if scope == "npi" else "COMPLEMENT_plain"
        for form in FORMS:
            base_complement(r, scope, form, f"@QUOTER_{form}", "DIRECT_QUOTE")
            for content in (complement, "DIRECT_QUOTE"):
                base_complement(r, scope, form, f"@TELL_{form}", f"OBJECT_{scope}", content)


def desire_causative(r: Rules) -> None:
    r.verb_class("OBJECT_TO", ("want", "like"))
    for scope in SCOPES:
        r.add(f"BE_COMPLEMENT_{scope}", "made", f"INFINITIVE_{scope}")
        r.add(f"BE_COMPLEMENT_{scope}_gap", "made", f"INFINITIVE_{scope}_gap")


def negative_indefinites(r: Rules) -> None:
    r.lexicon["NEGATIVE_PRONOUN"] = {"nobody", "nothing"}
    r.add("NEGATIVE_NP_sg", "@NEGATIVE_PRONOUN")
    r.add("NEGATIVE_NP_sg", "no", "one")
    for modifier in ("REL_sg", "PP_plain"):
        r.add("NEGATIVE_NP_sg", "@NEGATIVE_PRONOUN", modifier)


def temporal_linkage(r: Rules) -> None:
    r.lexicon["TEMPORAL_LINK"] = {"after", "when", "while"}
    r.lexicon["TEMPORAL_NPI_LINK"] = {"before", "until"}
    r.add("TEMPORAL_CLAUSE", "@TEMPORAL_LINK", "CLAUSE_plain")
    r.add("TEMPORAL_CLAUSE", "@TEMPORAL_NPI_LINK", "CLAUSE_npi")
    r.add("ROOT", "TEMPORAL_CLAUSE", ",", "CLAUSE_plain")
    r.add("ROOT", "CLAUSE_plain", "TEMPORAL_CLAUSE")
    for scope in SCOPES:
        r.add(f"PP_{scope}", "before", "VP_ing_npi")
        r.add(f"PP_{scope}", "while", f"VP_ing_{scope}")


def evidential_linkage(r: Rules) -> None:
    r.verb_class("APPEARANCE", ("look", "sound", "seem"))
    for scope in SCOPES:
        for form in FORMS:
            base_complement(r, scope, form, f"@APPEARANCE_{form}", "as", "if", "CLAUSE_plain")
        for report in ("said", "reported"):
            r.add(f"BE_COMPLEMENT_{scope}", report, f"INFINITIVE_{scope}")
    for scope in FINITE_SCOPES:
        for auxiliary in BE["sg"]:
            for report in ("said", "reported"):
                r.add(f"CLAUSE_{scope}", "it", auxiliary, report, "that", f"CLAUSE_{scope}")


PARALLEL_PROPOSALS: dict[str, Callable[[Rules], None]] = {
    "path_dependents": path_dependents,
    "transfer_dependents": transfer_dependents,
    "stative_perception": stative_perception,
    "locative_result": locative_result,
    "floating_quantities": floating_quantities,
    "direct_report": direct_report,
    "desire_causative": desire_causative,
    "negative_indefinites": negative_indefinites,
    "temporal_linkage": temporal_linkage,
    "evidential_linkage": evidential_linkage,
}
