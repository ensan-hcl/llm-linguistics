from collections.abc import Callable

from .extensions import FORMS, SCOPES, Rules, existentials, subject_control


def contracted_existentials(r: Rules) -> None:
    existentials(r)
    for auxiliary, contracted, number in (
        ("is", "isn't", "sg"),
        ("are", "aren't", "pl"),
        ("was", "wasn't", "sg"),
        ("were", "weren't", "pl"),
    ):
        complement = f"EXISTENTIAL_NP_{number}_npi"
        for scope in ("plain", "npi"):
            r.add(f"CLAUSE_{scope}", "there", contracted, complement)
        r.add("QUESTION", contracted, "there", complement)
        r.add("QUESTION", auxiliary, "there", "not", complement)


def volitional_choice(r: Rules) -> None:
    subject_control(r)
    r.verb_class("VOLITION", ("want", "hope"))
    for form in FORMS:
        r.add(f"VP_{form}_plain", f"@VOLITION_{form}", "INFINITIVE_choice")


def optional_objects(r: Rules) -> None:
    r.verb_class("VI", ("repair", "read", "write", "sing"))


def article_sounds(r: Rules) -> None:
    for category, onset, additions in (
        ("N_sg", "vowel", {"hour", "honor"}),
        ("N_sg", "consonant", {"university", "european"}),
        ("ADJ", "vowel", {"honest"}),
        ("ADJ", "consonant", {"european", "one-year-old"}),
    ):
        r.lexicon[category].update(additions)
        r.lexicon.setdefault(f"{category}_{onset}", set()).update(additions)


def mass_nouns(r: Rules) -> None:
    r.lexicon["MASS"] = {"equipment", "information", "furniture", "advice", "water"}
    r.add("MASS_NOMINAL", "@MASS")
    r.add("MASS_NOMINAL", "@ADJ", "MASS_NOMINAL")
    r.add("MASS_NOMINAL", "MASS_NOMINAL", "PP_plain")
    r.add("NP_sg", "MASS_NOMINAL")
    r.add("NP_sg", "@DET_COMMON", "MASS_NOMINAL")
    r.add("NEGATIVE_NP_sg", "no", "MASS_NOMINAL")
    r.add("POLAR_NP_sg", "any", "MASS_NOMINAL")


def plural_only(r: Rules) -> None:
    r.lexicon["N_pl"].update(("scissors", "trousers", "glasses"))


def invariant_plural(r: Rules) -> None:
    for number in ("sg", "pl"):
        r.lexicon[f"N_{number}"].update(("sheep", "deer", "fish"))
    r.lexicon.setdefault("N_sg_consonant", set()).update(("sheep", "deer", "fish"))


def partitives(r: Rules) -> None:
    r.lexicon["N_sg"].update(("pair", "group", "set"))
    r.lexicon["N_pl"].update(("pairs", "groups", "sets"))
    r.lexicon.setdefault("N_sg_consonant", set()).update(("pair", "group", "set"))
    r.add("NBAR_sg", "@PARTITIVE_sg", "of", "OBJECT")
    r.add("NBAR_pl", "@PARTITIVE_pl", "of", "OBJECT")
    if "NBAR_sg_consonant" in r.productions:
        r.add("NBAR_sg_consonant", "@PARTITIVE_sg", "of", "OBJECT")
    if "NBAR_sg_npi_consonant" in r.productions:
        r.add("NBAR_sg_npi_consonant", "NBAR_sg_consonant")
    r.lexicon["PARTITIVE_sg"] = {"pair", "group", "set"}
    r.lexicon["PARTITIVE_pl"] = {"pairs", "groups", "sets"}


def collectives(r: Rules) -> None:
    r.lexicon["COLLECTIVE"] = {"committee", "team", "family"}
    r.lexicon["N_sg"].update(r.lexicon["COLLECTIVE"])
    r.lexicon.setdefault("N_sg_consonant", set()).update(r.lexicon["COLLECTIVE"])
    r.lexicon["N_pl"].update(("committees", "teams", "families"))
    r.add("SUBJECT_pl", "the", "@COLLECTIVE")


def genitives(r: Rules) -> None:
    r.add("GENITIVE", "NP_sg", "'s")
    r.add("GENITIVE", "NP_pl", "'")
    r.add("GENITIVE", "NP_pl", "'s")
    for number in ("sg", "pl"):
        r.add(f"NP_{number}", "GENITIVE", f"NBAR_{number}")


def comparative(r: Rules) -> None:
    r.lexicon["ADJ"].update(("tall", "old", "young", "careful", "quiet"))
    r.lexicon["SYNTHETIC_COMPARATIVE"] = {"taller", "older", "younger", "quieter"}
    r.lexicon["ANALYTIC_COMPARATIVE"] = {"careful", "ready", "tired"}
    r.add("COMPARATIVE", "@SYNTHETIC_COMPARATIVE")
    r.add("COMPARATIVE", "more", "@ANALYTIC_COMPARATIVE")
    for scope in SCOPES:
        r.add(f"BE_COMPLEMENT_{scope}", "COMPARATIVE")
        r.add(f"BE_COMPLEMENT_{scope}", "COMPARATIVE", "than", f"OBJECT_{scope}")


def result_degrees(r: Rules) -> None:
    for scope in SCOPES:
        embedded = "npi" if scope == "npi" else "plain"
        r.add(f"BE_COMPLEMENT_{scope}", "so", "@ADJ", "that", f"CLAUSE_{embedded}")


def degree_infinitives(r: Rules) -> None:
    r.infinitives()
    for scope in SCOPES:
        r.add(f"BE_COMPLEMENT_{scope}", "too", "@ADJ", f"INFINITIVE_{scope}")
        r.add(f"BE_COMPLEMENT_{scope}", "@ADJ", "enough", f"INFINITIVE_{scope}")


def comparative_clauses(r: Rules) -> None:
    for scope in SCOPES:
        for person, auxiliaries in (
            ("first", ("am", "was")),
            ("sg", ("is", "was")),
            ("pl", ("are", "were")),
        ):
            for auxiliary in auxiliaries:
                r.add("REDUCED_COMPARATIVE", f"SUBJECT_{person}", auxiliary)
        r.add(f"BE_COMPLEMENT_{scope}", "COMPARATIVE", "than", "REDUCED_COMPARATIVE")


def raising(r: Rules) -> None:
    r.verb_class("RAISE", ("seem", "appear"))
    r.infinitives()
    for scope in SCOPES:
        for form in FORMS:
            r.add(f"VP_{form}_{scope}", f"@RAISE_{form}", f"INFINITIVE_{scope}")


NOMINAL_PROPOSALS: dict[str, Callable[[Rules], None]] = {
    "contracted_existentials": contracted_existentials,
    "volitional_choice": volitional_choice,
    "optional_objects": optional_objects,
    "article_sounds": article_sounds,
    "mass_nouns": mass_nouns,
    "plural_only": plural_only,
    "invariant_plural": invariant_plural,
    "partitives": partitives,
    "collectives": collectives,
    "genitives": genitives,
    "comparative": comparative,
    "result_degrees": result_degrees,
    "degree_infinitives": degree_infinitives,
    "comparative_clauses": comparative_clauses,
    "raising": raising,
}
