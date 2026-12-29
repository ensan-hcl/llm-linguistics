from collections import defaultdict
from collections.abc import Callable

from llm_linguistics.chart import Rule, first_characters, index_lexicon, recognize

from .lexicon import entries

Add = Callable[..., None]
PERSONS = ("first", "sg", "pl")
FORMS = ("base", "sg", "past", "part", "ing")

# Subject features select a present form and the corresponding auxiliaries.
AGREEMENT = {
    "first": ("base", "do", "have", "am", "was"),
    "sg": ("sg", "does", "has", "is", "was"),
    "pl": ("base", "do", "have", "are", "were"),
}


def nominals(add: Add) -> None:
    add("PP", "@PREP", "OBJECT")
    for number in ("sg", "pl"):
        nominal = f"NBAR_{number}"
        noun_phrase = f"NP_{number}"
        add(nominal, f"@N_{number}")
        add(nominal, "@ADJ", nominal)
        add(nominal, nominal, "PP")
        add(nominal, nominal, f"REL_{number}")
        add(noun_phrase, "@DET", nominal)
        add("OBJECT", noun_phrase)
        add(f"SUBJECT_{number}", noun_phrase)
        add(f"SUBJECT_{number}", f"@SUBJ_{number}")
        for marker in ("that", "who"):
            add(f"REL_{number}", marker, f"PREDICATE_{number}")
    add("NP_sg", "@NAME")
    add("NP_pl", "NBAR_pl")
    add("SUBJECT_first", "i")
    add("SUBJECT_pl", "NP_sg", "and", "NP_sg")
    add("OBJECT", "@OBJ")


def predicates(add: Add) -> None:
    add("COMPLEMENT", "CLAUSE")
    add("COMPLEMENT", "that", "CLAUSE")
    add("BE_COMPLEMENT", "@ADJ")
    add("BE_COMPLEMENT", "OBJECT")
    add("BE_COMPLEMENT", "PP")
    add("BE_COMPLEMENT", "VP_ing")
    add("BE_COMPLEMENT", "PASSIVE")
    add("PASSIVE", "@VT_part")
    add("PASSIVE", "PASSIVE", "by", "OBJECT")
    for form in FORMS:
        vp = f"VP_{form}"
        add(vp, f"@VI_{form}")
        add(vp, f"@VT_{form}", "OBJECT")
        add(vp, f"@VC_{form}", "COMPLEMENT")
        add(vp, vp, "PP")
    for person, (present, do, have, be, past_be) in AGREEMENT.items():
        assert person in PERSONS
        subject = f"SUBJECT_{person}"
        predicate = f"PREDICATE_{person}"
        add("CLAUSE", subject, predicate)
        add(predicate, f"VP_{present}")
        add(predicate, "VP_past")
        for auxiliary, complement in (
            (do, "VP_base"),
            ("did", "VP_base"),
            (have, "VP_part"),
            ("had", "VP_part"),
            (be, "BE_COMPLEMENT"),
            (past_be, "BE_COMPLEMENT"),
            ("@MODAL", "VP_base"),
        ):
            add(predicate, auxiliary, complement)
            add(predicate, auxiliary, "not", complement)
            add("QUESTION", auxiliary, subject, complement)
            add("QUESTION", auxiliary, subject, "not", complement)


class Grammar:
    def __init__(self) -> None:
        rules: dict[str, list[Rule]] = defaultdict(list)

        def add(head: str, *rhs: str) -> None:
            rules[head].append(rhs)

        add("ROOT", "CLAUSE")
        add("ROOT", "QUESTION")
        nominals(add)
        predicates(add)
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
