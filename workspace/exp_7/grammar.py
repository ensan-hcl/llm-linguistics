from collections import defaultdict
from collections.abc import Callable
from functools import cache

from llm_linguistics.chart import Rule, first_characters, index_lexicon, recognize

from .lexicon import entries

Add = Callable[..., None]
FORMS = ("base", "sg", "past", "part", "ing")

# Subject features select a present form and the corresponding auxiliaries.
AGREEMENT = {
    "first": ("base", "do", "have", "am", "was"),
    "sg": ("sg", "does", "has", "is", "was"),
    "pl": ("base", "do", "have", "are", "were"),
}


SCOPES = ("plain", "choice", "npi")


def nominals(add: Add) -> None:
    for marker in ("that", "who"):
        add("REL_MARKER", marker)
    add("WH_SUBJECT_sg", "@WH_PRONOUN")
    for person in AGREEMENT:
        add("OBJECT_RELATIVE", f"SUBJECT_{person}", f"PREDICATE_{person}_plain_gap")
    for number in ("sg", "pl"):
        nominal = f"NBAR_{number}"
        noun_phrase = f"NP_{number}"
        add(nominal, f"@N_{number}")
        add(nominal, "@ADJ", nominal)
        add(nominal, nominal, "PP_plain")
        add(nominal, nominal, f"REL_{number}")
        add(f"WH_SUBJECT_{number}", "which", nominal)
        add("WH_PHRASE", f"WH_SUBJECT_{number}")
        add(noun_phrase, "@DET_COMMON", nominal)
        add(noun_phrase, f"@DET_{number}", nominal)
        for quantifier, function in (("no", "NEGATIVE"), ("any", "POLAR")):
            quantified = f"{function}_NP_{number}"
            add(quantified, quantifier, nominal)
            add(f"SUBJECT_{number}_{function}", quantified)
        add("OBJECT", noun_phrase)
        add("OBJECT", f"NEGATIVE_NP_{number}")
        add(f"SUBJECT_{number}", noun_phrase)
        add(f"SUBJECT_{number}", f"@SUBJ_{number}")
        add(f"REL_{number}", "REL_MARKER", f"PREDICATE_{number}_plain")
        add(f"REL_{number}", "REL_MARKER", "OBJECT_RELATIVE")
    add("NP_sg", "@NAME")
    add("NP_pl", "NBAR_pl")
    add("SUBJECT_first", "i")
    add("SUBJECT_pl", "NP_sg", "and", "NP_sg")
    add("OBJECT", "@OBJ")
    for scope in SCOPES:
        add(f"OBJECT_{scope}", "OBJECT")
        if scope != "plain":
            for number in ("sg", "pl"):
                add(f"OBJECT_{scope}", f"POLAR_NP_{number}")
        add(f"PP_{scope}", "@PREP", f"OBJECT_{scope}")


def verbs(add: Add) -> None:
    add("PASSIVE", "@VT_part")
    add("PASSIVE", "PASSIVE", "by", "OBJECT")
    add("PP_gap", "@PREP")
    for scope in SCOPES:
        # Free choice is local. NPI licensing can reach a verb's clausal complement.
        embedded = "plain" if scope == "choice" else scope
        complement = f"COMPLEMENT_{scope}"
        for extraction in ("", "_gap"):
            clause = f"CLAUSE_{embedded}{extraction}"
            add(complement + extraction, clause)
            add(complement + extraction, "that", clause)
        for predicate in ("@ADJ", f"OBJECT_{scope}", f"PP_{scope}", f"VP_ing_{scope}", "PASSIVE"):
            add(f"BE_COMPLEMENT_{scope}", predicate)
        add(f"BE_COMPLEMENT_{scope}_gap", f"VP_ing_{scope}_gap")
        add(f"BE_COMPLEMENT_{scope}_gap", "PP_gap")
        for form in FORMS:
            vp = f"VP_{form}_{scope}"
            add(vp, f"@VI_{form}")
            add(vp, f"@VT_{form}", f"OBJECT_{scope}")
            add(vp, f"@VC_{form}", complement)
            add(vp, f"@VQ_{form}", "INTERROGATIVE")
            add(f"{vp}_gap", f"@VT_{form}")
            add(f"{vp}_gap", f"@VC_{form}", f"{complement}_gap")
            add(f"{vp}_gap", vp, "PP_gap")
            for suffix in ("", "_gap"):
                add(vp + suffix, vp + suffix, f"PP_{scope}")
                if scope == "npi":
                    add(vp + suffix, "ever", vp + suffix)


def clauses(add: Add) -> None:
    @cache
    def tail(complement: str, scope: str, suffix: str = "") -> str:
        name = f"AUX_TAIL_{complement}_{scope}{suffix}"
        add(name, f"{complement}_{scope}{suffix}")
        add(name, "not", f"{complement}_npi{suffix}")
        return name

    add("ROOT", "WH_SUBJECT_CLAUSE")
    add("ROOT", "WH_PHRASE", "QUESTION_gap")
    add("INTERROGATIVE", "WH_SUBJECT_CLAUSE")
    add("INTERROGATIVE", "WH_PHRASE", "CLAUSE_npi_gap")
    for person, (present, do, have, be, past_be) in AGREEMENT.items():
        subject = f"SUBJECT_{person}"
        if person != "first":
            add("WH_SUBJECT_CLAUSE", f"WH_SUBJECT_{person}", f"PREDICATE_{person}_npi")
            add("CLAUSE_plain", f"{subject}_POLAR", f"MODAL_PREDICATE_{person}_plain")
            add("CLAUSE_npi", f"{subject}_POLAR", f"PREDICATE_{person}_npi")
        auxiliaries = (
            (do, "VP_base"),
            ("did", "VP_base"),
            (have, "VP_part"),
            ("had", "VP_part"),
            (be, "BE_COMPLEMENT"),
            (past_be, "BE_COMPLEMENT"),
        )
        for scope in ("plain", "npi"):
            predicate = f"PREDICATE_{person}_{scope}"
            modal_scope = "choice" if scope == "plain" else scope
            for suffix in ("", "_gap"):
                add(f"CLAUSE_{scope}{suffix}", subject, predicate + suffix)
                if person != "first":
                    add(
                        f"CLAUSE_{scope}{suffix}",
                        f"{subject}_NEGATIVE",
                        f"PREDICATE_{person}_npi{suffix}",
                    )
                modal_predicate = f"MODAL_PREDICATE_{person}_{scope}{suffix}"
                add(predicate + suffix, modal_predicate)
                add(modal_predicate, "@MODAL", tail("VP_base", modal_scope, suffix))
                for form in (present, "past"):
                    add(predicate + suffix, f"VP_{form}_{scope}{suffix}")
                for auxiliary, complement in auxiliaries:
                    add(predicate + suffix, auxiliary, tail(complement, scope, suffix))
        question_subject = f"QUESTION_SUBJECT_{person}"
        add(question_subject, subject)
        if person != "first":
            add(question_subject, f"{subject}_NEGATIVE")
            add(question_subject, f"{subject}_POLAR")
        for auxiliary, complement in (*auxiliaries, ("@MODAL", "VP_base")):
            for suffix in ("", "_gap"):
                add(
                    "QUESTION" + suffix,
                    auxiliary,
                    question_subject,
                    tail(complement, "npi", suffix),
                )


class Grammar:
    def __init__(self) -> None:
        rules: dict[str, list[Rule]] = defaultdict(list)

        def add(head: str, *rhs: str) -> None:
            rules[head].append(rhs)

        add("ROOT", "CLAUSE_plain")
        add("ROOT", "QUESTION")
        nominals(add)
        verbs(add)
        clauses(add)
        self.rules = {
            lhs: [
                tuple(part if part in rules or part.startswith("@") else part + " " for part in rhs)
                for rhs in options
            ]
            for lhs, options in rules.items()
        }
        lexicon = entries()
        self.words = set().union(*lexicon.values())
        self.lexicon = {key: {word + " " for word in words} for key, words in lexicon.items()}
        self.words.update(
            part[:-1]
            for alternatives in self.rules.values()
            for rhs in alternatives
            for part in rhs
            if part.endswith(" ")
        )
        self.first = first_characters(self.rules, self.lexicon)
        self.index = index_lexicon(self.lexicon)

    @staticmethod
    def tokens(sentence: str) -> list[str]:
        return (
            sentence.strip().lower().removesuffix(".").removesuffix("?").removesuffix("!").split()
        )

    def segmentable(self, sentence: str) -> bool:
        return all(word in self.words for word in self.tokens(sentence))

    def accepts(self, sentence: str) -> bool:
        tokens = self.tokens(sentence)
        if not set(tokens) <= self.words:
            return False
        return recognize(
            " ".join(tokens) + " ",
            self.rules,
            self.lexicon,
            first=self.first,
            lexical_index=self.index,
        )
