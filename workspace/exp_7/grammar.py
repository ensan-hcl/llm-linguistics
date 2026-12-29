import re
from collections import defaultdict
from collections.abc import Callable, Collection
from functools import cache
from pathlib import Path

from llm_linguistics.chart import Rule, first_characters, index_lexicon, recognize
from llm_linguistics.data import read_json

from .experiments.clausal_proposals import CLAUSAL_PROPOSALS
from .experiments.complement_proposals import COMPLEMENT_PROPOSALS
from .experiments.extensions import EXTENSIONS, Rules
from .experiments.nominal_proposals import NOMINAL_PROPOSALS
from .experiments.parallel_proposals import PARALLEL_PROPOSALS
from .lexicon import entries

HYPOTHESES = (
    EXTENSIONS | NOMINAL_PROPOSALS | CLAUSAL_PROPOSALS | COMPLEMENT_PROPOSALS | PARALLEL_PROPOSALS
)

Add = Callable[..., None]
FORMS = ("base", "sg", "past", "part", "ing")

# Subject features select a present form and the corresponding auxiliaries.
AGREEMENT = {
    "first": ("base", "do", "have", "am", "was"),
    "sg": ("sg", "does", "has", "is", "was"),
    "pl": ("base", "do", "have", "are", "were"),
}


FINITE_SCOPES = ("plain", "npi")
SCOPES = ("plain", "choice", "npi")
SUBJECT_EXTRACTIONS = ("_subject_sg", "_subject_pl")
EXTRACTIONS = ("", "_gap", *SUBJECT_EXTRACTIONS)


def nominals(add: Add) -> None:
    for marker in ("that", "who"):
        add("REL_MARKER", marker)
    add("WH_SUBJECT_sg", "@WH_PRONOUN")
    add("OBJECT_REL_MARKER")
    add("OBJECT_REL_MARKER", "REL_MARKER")
    for scope in ("plain", "npi"):
        for person in AGREEMENT:
            add(f"OBJECT_RELATIVE_{scope}", f"SUBJECT_{person}", f"PREDICATE_{person}_{scope}_gap")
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
        if number == "sg":
            add(noun_phrase, "@DET_INDEFINITE", nominal)
        for quantifier, function in (("no", "NEGATIVE"), ("any", "POLAR")):
            quantified = f"{function}_NP_{number}"
            add(quantified, quantifier, nominal)
            add(f"SUBJECT_{number}_{function}", quantified)
        add("OBJECT", noun_phrase)
        add("OBJECT", f"NEGATIVE_NP_{number}")
        add(f"SUBJECT_{number}", noun_phrase)
        add(f"SUBJECT_{number}", f"@SUBJ_{number}")
        scoped_nominal = f"{nominal}_npi"
        add(scoped_nominal, nominal)
        add(scoped_nominal, scoped_nominal, f"REL_{number}_npi")
        for scope, relative in (("plain", f"REL_{number}"), ("npi", f"REL_{number}_npi")):
            add(relative, "REL_MARKER", f"PREDICATE_{number}_{scope}")
            add(relative, "OBJECT_REL_MARKER", f"OBJECT_RELATIVE_{scope}")
    add("NP_sg", "@NAME")
    add("NP_pl", "NBAR_pl")
    add("SUBJECT_first", "i")
    add("SUBJECT_pl", "NP_sg", "and", "NP_sg")
    add("OBJECT", "@OBJ")
    add("OBJECT_npi", "@DET_INDEFINITE", "NBAR_sg_npi")
    add("OBJECT_npi", "NBAR_pl_npi")
    for scope in SCOPES:
        add(f"OBJECT_{scope}", "OBJECT")
        if scope != "plain":
            for number in ("sg", "pl"):
                add(f"OBJECT_{scope}", f"POLAR_NP_{number}")
        add(f"PP_{scope}", "@PREP", f"OBJECT_{scope}")
        add(f"PP_{scope}", "without", "OBJECT_npi")


def verbs(add: Add) -> None:
    add("PASSIVE", "@VT_part")
    add("PASSIVE", "PASSIVE", "by", "OBJECT")
    add("PP_gap", "@PREP")
    add("PP_gap", "without")
    add("DECLARATIVE_MARKER")
    add("DECLARATIVE_MARKER", "that")
    for scope in FINITE_SCOPES:
        for extraction in EXTRACTIONS:
            add(
                f"COMPLEMENT_{scope}{extraction}",
                "DECLARATIVE_MARKER",
                f"CLAUSE_{scope}{extraction}",
            )
        for number in ("sg", "pl"):
            # An overt complementizer requires an overt subject in this clause.
            add(f"COMPLEMENT_{scope}_subject_{number}", f"PREDICATE_{number}_{scope}")
    for scope in SCOPES:
        # Free choice is local. NPI licensing can reach a selected clause.
        complement = "COMPLEMENT_plain" if scope == "choice" else f"COMPLEMENT_{scope}"
        for predicate in ("@ADJ", f"OBJECT_{scope}", f"PP_{scope}", f"VP_ing_{scope}", "PASSIVE"):
            add(f"BE_COMPLEMENT_{scope}", predicate)
        for extraction in EXTRACTIONS[1:]:
            add(f"BE_COMPLEMENT_{scope}{extraction}", f"VP_ing_{scope}{extraction}")
        add(f"BE_COMPLEMENT_{scope}_gap", "PP_gap")
        for form in FORMS:
            vp = f"VP_{form}_{scope}"
            add(vp, f"@VI_{form}")
            add(vp, f"@VT_{form}", f"OBJECT_{scope}")
            add(vp, f"@VC_{form}", complement)
            add(vp, f"@VQ_{form}", "INTERROGATIVE")
            add(f"{vp}_gap", f"@VT_{form}")
            add(f"{vp}_gap", vp, "PP_gap")
            for extraction in EXTRACTIONS[1:]:
                add(vp + extraction, f"@VC_{form}", complement + extraction)
            for suffix in EXTRACTIONS:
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

    for scope in FINITE_SCOPES:
        modal_scope = "choice" if scope == "plain" else scope
        for extraction in EXTRACTIONS:
            add(
                f"MODAL_PREDICATE_{scope}{extraction}",
                "@MODAL",
                tail("VP_base", modal_scope, extraction),
            )

    add("ROOT", "WH_SUBJECT_CLAUSE")
    add("ROOT", "WH_PHRASE", "QUESTION_gap")
    add("INTERROGATIVE", "WH_SUBJECT_CLAUSE")
    add("INTERROGATIVE", "WH_PHRASE", "CLAUSE_npi_gap")
    add("INTERROGATIVE", "@POLAR_COMP", "CLAUSE_npi")
    for number in ("sg", "pl"):
        add("ROOT", f"WH_SUBJECT_{number}", f"QUESTION_subject_{number}")
        add("INTERROGATIVE", f"WH_SUBJECT_{number}", f"CLAUSE_npi_subject_{number}")
    for person, (present, do, have, be, past_be) in AGREEMENT.items():
        subject = f"SUBJECT_{person}"
        if person != "first":
            add("WH_SUBJECT_CLAUSE", f"WH_SUBJECT_{person}", f"PREDICATE_{person}_npi")
            add("CLAUSE_plain", f"{subject}_POLAR", "MODAL_PREDICATE_plain")
            add("CLAUSE_npi", f"{subject}_POLAR", f"PREDICATE_{person}_npi")
        auxiliaries = (
            (do, "VP_base"),
            ("did", "VP_base"),
            (have, "VP_part"),
            ("had", "VP_part"),
            (be, "BE_COMPLEMENT"),
            (past_be, "BE_COMPLEMENT"),
        )
        for scope in FINITE_SCOPES:
            predicate = f"PREDICATE_{person}_{scope}"
            for suffix in EXTRACTIONS:
                add(f"CLAUSE_{scope}{suffix}", subject, predicate + suffix)
                if person != "first":
                    add(
                        f"CLAUSE_{scope}{suffix}",
                        f"{subject}_NEGATIVE",
                        f"PREDICATE_{person}_npi{suffix}",
                    )
                add(predicate + suffix, f"MODAL_PREDICATE_{scope}{suffix}")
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
            for suffix in EXTRACTIONS:
                add(
                    "QUESTION" + suffix,
                    auxiliary,
                    question_subject,
                    tail(complement, "npi", suffix),
                )


class Grammar:
    def __init__(self, extensions: Collection[str] | None = None) -> None:
        if extensions is None:
            extensions = read_json(Path(__file__).with_name("active.json"))
        if unknown := set(extensions) - HYPOTHESES.keys():
            raise ValueError(f"Unknown English extensions: {sorted(unknown)}")
        self.extensions = tuple(name for name in HYPOTHESES if name in extensions)
        rules: dict[str, list[Rule]] = defaultdict(list)

        def add(head: str, *rhs: str) -> None:
            rules[head].append(rhs)

        add("ROOT", "CLAUSE_plain")
        add("ROOT", "QUESTION")
        nominals(add)
        verbs(add)
        clauses(add)
        lexicon = {name: words.copy() for name, words in entries().items()}
        program = Rules(rules, lexicon)
        for extension in self.extensions:
            HYPOTHESES[extension](program)
        self.rules = {
            lhs: [
                tuple(part if part in rules or part.startswith("@") else part + " " for part in rhs)
                for rhs in options
            ]
            for lhs, options in rules.items()
        }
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
        text = sentence.strip().lower().replace("’", "'").replace(",", " , ").rstrip(".?!")
        text = re.sub(r"(?<=[a-z])('s|(?<=s)')(?= |$)", r" \1", text)
        text = re.sub(r'[.!?](?=")', "", text).replace('"', ' " ')
        return text.split()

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
