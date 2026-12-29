from collections.abc import Callable
from dataclasses import dataclass

from llm_linguistics.chart import Rule

from ..lexicon import verb_forms

FORMS = ("base", "sg", "past", "part", "ing")
SCOPES = ("plain", "choice", "npi")
EXTRACTIONS = ("", "_gap", "_subject_sg", "_subject_pl")
PERSONS = ("first", "sg", "pl")


@dataclass
class Rules:
    productions: dict[str, list[Rule]]
    lexicon: dict[str, set[str]]

    def add(self, head: str, *rhs: str) -> None:
        alternatives = self.productions.setdefault(head, [])
        if rhs not in alternatives:
            alternatives.append(rhs)

    def verb_class(self, category: str, lemmas: tuple[str, ...]) -> None:
        irregular = {
            "try": {"past": "tried", "part": "tried"},
            "make": {"past": "made", "part": "made"},
            "let": {"past": "let", "part": "let", "ing": "letting"},
        }
        for lemma in lemmas:
            forms = verb_forms(lemma) | irregular.get(lemma, {})
            for form, surface in forms.items():
                self.lexicon.setdefault(f"{category}_{form}", set()).add(surface)

    def infinitives(self, extraction: str = "") -> None:
        for scope in SCOPES:
            self.add(f"INFINITIVE_{scope}{extraction}", "to", f"VP_base_{scope}{extraction}")


def articles(r: Rules) -> None:
    onset_phrases = ("NBAR_sg", "NBAR_sg_npi")
    for onset, article in (("vowel", "an"), ("consonant", "a")):
        for lexeme in ("N_sg", "ADJ"):
            r.lexicon[f"{lexeme}_{onset}"] = {
                word for word in r.lexicon[lexeme] if (word[0] in "aeiou") == (onset == "vowel")
            }
        for phrase in onset_phrases:
            for first, *rest in r.productions[phrase]:
                if first in onset_phrases or first in ("@N_sg", "@ADJ"):
                    r.add(f"{phrase}_{onset}", f"{first}_{onset}", *rest)
        r.add("NP_sg", article, f"NBAR_sg_{onset}")
        r.add("OBJECT_npi", article, f"NBAR_sg_npi_{onset}")
    r.productions["NP_sg"].remove(("@DET_INDEFINITE", "NBAR_sg"))
    r.productions["OBJECT_npi"].remove(("@DET_INDEFINITE", "NBAR_sg_npi"))


def adjective_infinitives(
    r: Rules, *, extractions: tuple[str, ...] = ("",), free_choice: bool = False
) -> None:
    r.lexicon["TO_ADJ"] = {"ready", "happy"}
    for extraction in extractions:
        r.infinitives(extraction)
        for scope in SCOPES:
            complement_scope = "choice" if free_choice and scope == "plain" else scope
            r.add(
                f"BE_COMPLEMENT_{scope}{extraction}",
                "@TO_ADJ",
                f"INFINITIVE_{complement_scope}{extraction}",
            )


def definite_scope(r: Rules) -> None:
    for number in ("sg", "pl"):
        r.add("OBJECT_npi", "the", f"NBAR_{number}_npi")


def existentials(r: Rules) -> None:
    for number, auxiliaries in (("sg", ("is", "was")), ("pl", ("are", "were"))):
        np = f"EXISTENTIAL_NP_{number}"
        r.add(np, f"NP_{number}")
        r.add(np, f"NEGATIVE_NP_{number}")
        r.add(f"{np}_npi", np)
        r.add(f"{np}_npi", f"POLAR_NP_{number}")
        for auxiliary in auxiliaries:
            for scope in ("plain", "npi"):
                complement = np if scope == "plain" else f"{np}_npi"
                r.add(f"CLAUSE_{scope}", "there", auxiliary, complement)
                r.add(f"CLAUSE_{scope}", "there", auxiliary, "not", f"{np}_npi")
            r.add("QUESTION", auxiliary, "there", f"{np}_npi")


def coordination(r: Rules) -> None:
    r.productions["SUBJECT_pl"].remove(("NP_sg", "and", "NP_sg"))
    for member in ("NP_sg", "NP_pl", "@SUBJ_sg", "@SUBJ_pl", "SUBJECT_first"):
        r.add("SUBJECT_CONJUNCT", member)
    r.add("SUBJECT_pl", "SUBJECT_CONJUNCT", "and", "SUBJECT_CONJUNCT")
    r.add("OBJECT", "OBJECT", "and", "OBJECT")


def double_objects(r: Rules) -> None:
    r.verb_class("DIT", ("send", "write"))
    for scope in SCOPES:
        for form in FORMS:
            r.add(f"VP_{form}_{scope}", f"@DIT_{form}", f"OBJECT_{scope}", f"OBJECT_{scope}")


def retained_objects(r: Rules) -> None:
    double_objects(r)
    r.verb_class("DIT", ("read",))
    for scope in SCOPES:
        passive = f"DIT_PASSIVE_{scope}"
        r.add(f"BE_COMPLEMENT_{scope}", passive)
        r.add(passive, "@DIT_part", f"OBJECT_{scope}")
        r.add(passive, passive, "by", "OBJECT")


def subject_control(r: Rules) -> None:
    r.verb_class("SUBJECT_TO", ("try", "want", "hope"))
    r.infinitives()
    for scope in SCOPES:
        for form in FORMS:
            r.add(f"VP_{form}_{scope}", f"@SUBJECT_TO_{form}", f"INFINITIVE_{scope}")


def object_control(r: Rules) -> None:
    r.verb_class("OBJECT_TO", ("persuade", "ask", "expect"))
    r.infinitives()
    for scope in SCOPES:
        for form in FORMS:
            r.add(
                f"VP_{form}_{scope}", f"@OBJECT_TO_{form}", f"OBJECT_{scope}", f"INFINITIVE_{scope}"
            )


def bare_complements(r: Rules) -> None:
    r.verb_class("OBJECT_BARE", ("make", "let", "see", "hear"))
    for scope in SCOPES:
        for form in FORMS:
            r.add(
                f"VP_{form}_{scope}", f"@OBJECT_BARE_{form}", f"OBJECT_{scope}", f"VP_base_{scope}"
            )


def auxiliary_chains(r: Rules) -> None:
    # The complement of do has the lexical base form. Other base forms admit auxiliaries.
    for alternatives in tuple(r.productions.values()):
        for index, rhs in enumerate(alternatives):
            if rhs and rhs[0] in {"do", "does", "did"} and rhs[-1].startswith("AUX_TAIL_VP_base_"):
                tail = rhs[-1]
                lexical_tail = tail.replace("AUX_TAIL_VP_base_", "AUX_TAIL_LEXICAL_BASE_")
                for parts in r.productions[tail]:
                    original = parts[-1]
                    lexical_base = original.replace("VP_base_", "LEXICAL_BASE_")
                    for expansion in r.productions[original]:
                        r.add(
                            lexical_base,
                            *(lexical_base if part == original else part for part in expansion),
                        )
                    r.add(lexical_tail, *parts[:-1], lexical_base)
                alternatives[index] = (*rhs[:-1], lexical_tail)
    for scope in SCOPES:
        for extraction in EXTRACTIONS:
            for form, auxiliary, complement in (
                ("base", "have", "VP_part"),
                ("base", "be", "BE_COMPLEMENT"),
                ("part", "been", "BE_COMPLEMENT"),
                ("ing", "being", "BE_COMPLEMENT"),
            ):
                r.add(
                    f"VP_{form}_{scope}{extraction}", auxiliary, f"{complement}_{scope}{extraction}"
                )
                r.add(
                    f"VP_{form}_{scope}{extraction}",
                    auxiliary,
                    "not",
                    f"{complement}_npi{extraction}",
                )


def contractions(r: Rules) -> None:
    forms = {
        "do": "don't",
        "does": "doesn't",
        "did": "didn't",
        "is": "isn't",
        "are": "aren't",
        "was": "wasn't",
        "were": "weren't",
        "have": "haven't",
        "has": "hasn't",
        "had": "hadn't",
        "can": "can't",
        "could": "couldn't",
        "will": "won't",
        "would": "wouldn't",
        "should": "shouldn't",
        "must": "mustn't",
    }
    r.lexicon["NEG_MODAL"] = {forms[word] for word in r.lexicon["MODAL"] if word in forms}
    for head, alternatives in tuple(r.productions.items()):
        for rhs in tuple(alternatives):
            if not rhs or not rhs[-1].startswith("AUX_TAIL_"):
                continue
            negative = "@NEG_MODAL" if rhs[0] == "@MODAL" else forms.get(rhs[0])
            if negative:
                for expansion in r.productions[rhs[-1]]:
                    if expansion[0] == "not":
                        r.add(head, negative, *rhs[1:-1], *expansion[1:])


def conditionals(r: Rules) -> None:
    r.add("CONDITION", "if", "CLAUSE_npi")
    r.add("ROOT", "CONDITION", ",", "CLAUSE_plain")
    r.add("ROOT", "CLAUSE_plain", "CONDITION")


def few(r: Rules) -> None:
    r.lexicon["DET_pl"].add("many")
    r.add("SUBJECT_pl_NEGATIVE", "few", "NBAR_pl")
    r.add("NP_pl", "a", "few", "NBAR_pl")


def only(r: Rules) -> None:
    for scope in ("plain", "npi"):
        for person in PERSONS:
            for extraction in EXTRACTIONS:
                r.add(
                    f"CLAUSE_{scope}{extraction}",
                    "only",
                    f"SUBJECT_{person}",
                    f"PREDICATE_{person}_npi{extraction}",
                )


def polar_pronouns(r: Rules) -> None:
    r.lexicon["POLAR_PRONOUN"] = {"anyone", "anybody", "anything"}
    r.add("POLAR_NP_sg", "@POLAR_PRONOUN")
    r.add("POLAR_NP_sg", "@POLAR_PRONOUN", "REL_sg")


def adjunct_questions(r: Rules) -> None:
    r.lexicon["WH_ADVERB"] = {"where", "when", "how", "why"}
    r.add("ROOT", "@WH_ADVERB", "QUESTION")
    r.add("INTERROGATIVE", "@WH_ADVERB", "CLAUSE_npi")


def relative_markers(r: Rules) -> None:
    r.add("REL_MARKER", "which")
    r.add("OBJECT_REL_MARKER", "whom")


def wonder(r: Rules) -> None:
    r.verb_class("VQ", ("wonder",))


def adjective_extraction(r: Rules) -> None:
    adjective_infinitives(r, extractions=("", "_gap"), free_choice=True)


EXTENSIONS: dict[str, Callable[[Rules], None]] = {
    "articles": articles,
    "adjective_infinitives": adjective_infinitives,
    "definite_scope": definite_scope,
    "existentials": existentials,
    "coordination": coordination,
    "double_objects": double_objects,
    "retained_objects": retained_objects,
    "subject_control": subject_control,
    "object_control": object_control,
    "bare_complements": bare_complements,
    "auxiliary_chains": auxiliary_chains,
    "contractions": contractions,
    "conditionals": conditionals,
    "few": few,
    "only": only,
    "polar_pronouns": polar_pronouns,
    "adjunct_questions": adjunct_questions,
    "relative_markers": relative_markers,
    "wonder": wonder,
    "adjective_extraction": adjective_extraction,
}
