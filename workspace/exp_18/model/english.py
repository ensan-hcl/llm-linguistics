import re
from collections import defaultdict
from functools import cached_property
from itertools import pairwise

from llm_linguistics.chart import Rule, recognize

from .constructions import Construction, english_degree_state, english_result_projections
from .english_lexicon import (
    BRIDGE_PARTICLES,
    CONSTRUCTION_BY_WORD,
    DIRECTIONAL_PREPOSITIONS,
    MASS,
    closed_classes,
    complement_projections,
    inflection_stems,
    vowel_onset,
)
from .english_rules import build_rules
from .frames import MAKE_FORMS, particle_projections, predicate_projections
from .nominal import INANIMATE, OPEN, PERSON, REFERENT_KINDS, Nominal
from .storage import adverb_form, plural
from .text import tokens_for

EN_REFERENTS = {
    Nominal.MALE: [
        "he",
        "man",
        "boy",
        "gentleman",
        "sir",
        "uncle",
        "brother",
        "father",
        "husband",
        "son",
        "nephew",
        "grandfather",
        "grandson",
        "king",
        "actor",
    ],
    Nominal.FEMALE: [
        "she",
        "woman",
        "girl",
        "lady",
        "aunt",
        "sister",
        "mother",
        "wife",
        "daughter",
        "niece",
        "grandmother",
        "granddaughter",
        "queen",
        "actress",
    ],
    Nominal.COLLECTIVE: [
        "committee",
        "government",
        "legislature",
        "team",
        "council",
        "board",
        "family",
        "crew",
        "staff",
    ],
    Nominal.OTHER: [
        "bank",
        "library",
        "movie",
        "museum",
        "play",
        "university",
        "nose",
        "mountain",
        "shoe",
        "curtain",
        "sweater",
        "coat",
        "sock",
        "popsicle",
        "eggplant",
        "it",
        "report",
        "cabinet",
        "equipment",
        "furniture",
        "label",
        "letter",
        "memo",
        "paint",
        "poster",
        "print",
        "receipt",
        "recipe",
        "record",
        "shelf",
        "sign",
        "spinach",
        "broccoli",
        "bicycle",
        "bike",
        "building",
        "school",
        "drawer",
        "screen",
        "chair",
        "jacket",
        "hat",
        "rain",
        "sweater",
    ],
    Nominal.ANIMAL: [
        "cat",
        "dog",
        "bird",
        "horse",
        "cow",
        "fish",
        "rabbit",
        "mouse",
        "tiger",
        "lion",
        "elephant",
    ],
}
EN_NOUN_KINDS = {noun: kind for kind, nouns in EN_REFERENTS.items() for noun in nouns}
REFERENT_TAGS = {kind: tag for tag, kind in REFERENT_KINDS.items()}
NONPERSON_NAMES = frozenset(
    [
        "balkans",
        "borgias",
        "churchill",
        "clintons",
        "do",
        "french",
        "great",
        "harvard",
        "i",
        "impressionists",
        "lakes",
        "lutherans",
        "spain",
        "the",
        "university",
    ]
)

VERB_ONLY_ROOTS = {
    "agree",
    "apologize",
    "collaborate",
    "concur",
    "conspire",
    "consist",
    "depend",
    "disagree",
}

INVARIANT_NUMBER = {
    "aircraft",
    "bison",
    "deer",
    "elk",
    "fish",
    "moose",
    "offspring",
    "series",
    "sheep",
    "species",
}

PLURAL_SPELLING_WITH_SINGULAR_READINGS = {
    "acoustics",
    "athletics",
    "barracks",
    "corps",
    "crossroads",
    "economics",
    "ethics",
    "gallows",
    "headquarters",
    "mathematics",
    "means",
    "news",
    "physics",
    "politics",
    "statistics",
    "works",
}

NOMINAL_MEASURES = (
    ("at", "least", "as", "many"),
    ("at", "most", "as", "many"),
    ("almost", "as", "many"),
    ("just", "as", "many"),
    ("as", "many"),
    ("a", "lot"),
    ("a", "few"),
)
COMPARATIVE_MARKERS = {"almost": {"APPROX"}, "just": {"APPROX"}, "as": {"AS"}}
MEASURE_INITIALS = {phrase[0] for phrase in NOMINAL_MEASURES}
DEMONSTRATIVE_NUMBER = {"this": "N_SG", "that": "N_SG", "these": "N_PL", "those": "N_PL"}


def articles_agree(tokens: list[str]) -> bool:
    for article, following in pairwise(tokens):
        if article.lower() in {"a", "an"}:
            onset = vowel_onset(following)
            if onset is not None and onset != (article.lower() == "an"):
                return False
    return True


ADJECTIVAL_SUFFIXES = ("ous", "less", "istic", "esque", "oidal", "ical")
ADJECTIVAL_OR_NOMINAL_SUFFIXES = ("ful", "ive", "able", "ible", "ish", "ian")


COMPARATIVE_IRREGULAR = {"better", "worse", "farther", "further", "older", "elder"}


def is_productive_adjective(word: str) -> bool:
    return (
        len(word) >= 5
        and word.isalpha()
        and word.endswith(ADJECTIVAL_SUFFIXES + ADJECTIVAL_OR_NOMINAL_SUFFIXES)
    )


def adverb_stems(word: str) -> set[str]:
    if not word.endswith("ly"):
        return set()
    stems = {word[:-2], word[:-2] + "le", word.removesuffix("ally")}
    if word.endswith("ily"):
        stems.add(word[:-3] + "y")
    return {stem for stem in stems if stem.isalpha() and adverb_form(stem) == word}


def comparative_stems(word: str) -> set[str]:
    if not word.endswith("er"):
        return set()
    stem = word[:-2]
    stems = {stem, stem + "e"}
    if stem[-2:-1] == stem[-1:]:
        stems.add(stem[:-1])
    if stem.endswith("i"):
        stems.add(stem[:-1] + "y")
    return {
        candidate
        for candidate in stems
        if len(re.findall(r"[aeiouy]+", candidate.rstrip("e"))) <= 1
        or candidate.endswith(("y", "le", "ow", "er"))
        or candidate in {"quiet", "common", "polite", "pleasant"}
    }


IRREGULAR_NOUN_FORMS = {
    "man": "men",
    "woman": "women",
    "child": "children",
    "goose": "geese",
    "mouse": "mice",
    "tooth": "teeth",
    "foot": "feet",
    "ox": "oxen",
    "analysis": "analyses",
    "hypothesis": "hypotheses",
    "paralysis": "paralyses",
    "parenthesis": "parentheses",
    "oasis": "oases",
    "fungus": "fungi",
    "cactus": "cacti",
    "criterion": "criteria",
    "phenomenon": "phenomena",
    "thesis": "theses",
    "crisis": "crises",
    "diagnosis": "diagnoses",
}
IRREGULAR_NOUN_NUMBER = dict.fromkeys(IRREGULAR_NOUN_FORMS, "N_SG") | dict.fromkeys(
    (*IRREGULAR_NOUN_FORMS.values(), "people", "police"), "N_PL"
)
HUMAN_COMPOUND_STEMS = {
    "chair",
    "fire",
    "police",
    "fisher",
    "business",
    "handy",
    "work",
    "spokes",
    "mail",
    "crafts",
    "repair",
    "gentle",
}
TAG_BINDERS = {
    "i": ("first",),
    "you": ("plural",),
    "we": ("plural",),
    "they": ("plural",),
    "he": ("third_male", "third_person", "third_animal", "third_unknown"),
    "she": ("third_female", "third_person", "third_animal", "third_unknown"),
    "it": ("third_inanimate", "third_animal", "third_collective", "third_unknown"),
}
TAG_CLITICS = {
    "am": "'m",
    "is": "'s",
    "are": "'re",
    "has": "'s",
    "have": "'ve",
    "had": "'d",
    "will": "'ll",
    "would": "'d",
}


NONPOSSESSIVE_CLITIC_HOSTS = {
    "he",
    "she",
    "it",
    "that",
    "this",
    "there",
    "here",
    "who",
    "what",
    "where",
    "when",
    "why",
    "how",
    "let",
}

SINGULAR_S_ENDINGS = ("ss", "sis", "itis", "us")
NEGATIVE_ADJECTIVE_PREFIXES = {"un": "", "im": "bmp", "il": "l", "ir": "r", "in": ""}


def negative_adjective_stems(word: str) -> set[str]:
    return {
        word[len(prefix) :]
        for prefix, onsets in NEGATIVE_ADJECTIVE_PREFIXES.items()
        if word.startswith(prefix)
        and len(word) >= len(prefix) + 3
        and (not onsets or word[len(prefix)] in onsets)
    }


OBJECT_BINDERS = {
    "me": "first",
    "you": "plural",
    "him": "third_male",
    "her": "third_female",
    "it": "third_inanimate",
    "us": "plural",
    "them": "plural",
}


def auxiliary_tag(tokens: list[str]) -> tuple[int, str, str] | None:
    if len(tokens) < 4 or tokens[-1].lower() not in TAG_BINDERS:
        return None
    pronoun = tokens[-1].lower()
    start = -4 if tokens[-2].lower() in {"n't", "not"} else -3
    if tokens[start] != "," or (tokens[0].lower() in TAG_BINDERS and tokens[0].lower() != pronoun):
        return None
    auxiliary = tokens[start + 1].lower()
    if auxiliary == "are" and pronoun == "i" and start == -4:
        auxiliary = "am"
    return len(tokens) + start, pronoun, auxiliary


class English:
    tokens = staticmethod(tokens_for)

    def __init__(self, lexicon: dict[str, list[str]], disabled: str = "") -> None:
        self.disabled = disabled
        name_kinds = {"MASCULINE_NAME": Nominal.MALE, "FEMININE_NAME": Nominal.FEMALE}
        name_attributes = {*name_kinds, "ATTESTED_NAME"}
        self.open_words = {}
        self.name_genders = {}
        names = set()
        for word, tags in lexicon.items():
            if "ATTESTED_NAME" in tags:
                names.add(word)
                for label, kind in name_kinds.items():
                    if label in tags:
                        self.name_genders[word] = kind
            ordinary = set(tags) - name_attributes
            if ordinary:
                self.open_words[word] = ordinary
        self.names = frozenset(names)
        self.personal_names = self.names - NONPERSON_NAMES
        self.derived_adverbs = {
            adverb_form(word)
            for word, tags in self.open_words.items()
            if "ADJ" in tags and word.isalpha() and not word.endswith("ly")
        }
        self.closed_words = closed_classes()
        self.rules = build_rules(disabled=disabled)

    def derives_negative_adjective(self, word: str) -> bool:
        return any(
            "ADJ" in self.open_words.get(stem, ()) or is_productive_adjective(stem)
            for stem in negative_adjective_stems(word)
        )

    def is_productive_adverb(self, word: str) -> bool:
        return any(
            (is_productive_adjective(stem) or self.derives_negative_adjective(stem))
            and stem not in self.open_words
            and stem not in self.closed_words
            for stem in adverb_stems(word)
        )

    @cached_property
    def scoped_rules(self) -> dict[str, list[Rule]]:
        return build_rules(polarity=True, disabled=self.disabled)

    def is_human_compound_plural(self, word: str) -> bool:
        if not word.endswith("men") or len(word) < 6 or word in self.names:
            return False
        stem = word[:-3]
        return stem in HUMAN_COMPOUND_STEMS or "N_SG" in self.open_words.get(stem + "man", ())

    def genitive_categories(self, spelling: str) -> set[str]:
        word = spelling.lower()
        if word.endswith("'s") and len(word) > 2:
            possessor = word[:-2]
            if possessor in NONPOSSESSIVE_CLITIC_HOSTS:
                return set()
        elif word.endswith("s'"):
            possessor = word[:-1]
        else:
            return set()
        plural_possessor = (
            (word.endswith("s'") and possessor not in self.names)
            or IRREGULAR_NOUN_NUMBER.get(possessor) == "N_PL"
            or self.is_human_compound_plural(possessor)
        )
        return {"GENITIVE", "GENITIVE_PL" if plural_possessor else "GENITIVE_SG"}

    def categories(self, token: str, position: int) -> set[str]:
        word = token.lower()
        if genitive := self.genitive_categories(word):
            return genitive
        construction = CONSTRUCTION_BY_WORD.get(word, set()) | BRIDGE_PARTICLES.get(word, set())
        construction |= COMPARATIVE_MARKERS.get(word, set())
        if word in DIRECTIONAL_PREPOSITIONS:
            construction |= {"PREP"}
        if word in self.closed_words:
            tags = self.closed_words[word] | construction
            if word in {"have", "has", "had"}:
                return tags | {
                    tag if tag.startswith("CONTROL_") else tag.replace("V_", "POSSESS_")
                    for tag in self.open_words.get(word, ())
                    if tag.startswith(("V_", "CONTROL_"))
                }
            if word in {"do", "does", "did"}:
                return tags | {
                    tag
                    for tag in self.open_words.get(word, ())
                    if tag.startswith(("V_", "CONTROL_"))
                }
            if word == "like":
                return tags | (set(self.open_words.get(word, ())) - {"ADJ"}) | {"ATTRIBUTIVE"}
            if tags & {"TIME_UNIT", "BARE_PLACE", "TRANSPORT"}:
                return tags | set(self.open_words.get(word, ())) | {"N_SG"}
            return tags
        if token.isdecimal():
            return {"DET_SG"} if int(token) == 1 else {"DET_PL", "CARD_PL"}
        if not word[0].isalpha():
            return set()
        tags = set(self.open_words.get(word, ()))
        if not tags and word not in self.names:
            if is_productive_adjective(word):
                tags.add("ADJ")
                if word.endswith(ADJECTIVAL_OR_NOMINAL_SUFFIXES):
                    tags.add("N_SG")
            elif self.derives_negative_adjective(word):
                tags.add("ADJ")
        if construction & {
            "TOUGH_ADJ",
            "CLAUSAL_PROPERTY",
            "RAISING_ADJ",
            "CONTROL_ADJ",
        } and word not in {
            "about",
            "soon",
        }:
            tags.add("ADJ")
        if word in self.derived_adverbs or self.is_productive_adverb(word):
            tags.add("ADVERB")
        if tags & {"V_BASE", "V_SG"} and not VERB_ONLY_ROOTS.intersection(inflection_stems(word)):
            if "V_BASE" in tags:
                tags.add("N_SG")
            if "V_SG" in tags:
                tags.add("N_PL")
        if word in MASS:
            tags.add("N_MASS")
        if token[0].isupper() and (position or not tags or word in self.names):
            tags.add("NAME")
        if not tags:
            tags.add(
                "N_PL" if word.endswith("s") and not word.endswith(SINGULAR_S_ENDINGS) else "N_SG"
            )
            if word.endswith("ly"):
                tags.add("ADVERB")
            elif word.endswith(("ous", "ful", "less", "able", "ive", "ic")):
                tags.add("ADJ")
        if "NAME" in tags and word.endswith("s"):
            tags.add("PL_NAME")
            if not position and word not in self.names and word not in self.open_words:
                tags.add("N_PL")
        if number := IRREGULAR_NOUN_NUMBER.get(word):
            tags -= {"N_SG", "N_PL"}
            tags.add(number)
        if (
            "N_PL" in tags
            and "N_SG" in tags
            and "V_SG" in tags
            and word not in PLURAL_SPELLING_WITH_SINGULAR_READINGS
            and any(
                root != word
                and root not in VERB_ONLY_ROOTS
                and {"N_SG", "V_BASE"}.intersection(self.open_words.get(root, ()))
                and plural(root) == word
                for root in inflection_stems(word)
            )
        ):
            tags.discard("N_SG")
        if self.is_human_compound_plural(word):
            tags.discard("N_SG")
            tags.add("N_PL")
        if word in INVARIANT_NUMBER:
            tags.update(("N_SG", "N_PL"))
        return tags | construction

    def nominal_categories(self, token: str, labels: set[str]) -> set[str]:
        noun_roles = labels & {"N_SG", "NAME", "SUBJ_third"}
        if not noun_roles:
            return set()
        word = token.lower()
        kind = EN_NOUN_KINDS.get(word, INANIMATE if "N_MASS" in labels else OPEN)
        if word in self.personal_names and ("NAME" in labels or word not in EN_NOUN_KINDS):
            kind = self.name_genders.get(word, PERSON)
        if kind in (Nominal.OTHER, Nominal.VOLUME):
            kind = INANIMATE
        name = REFERENT_TAGS[kind]
        return {f"{role}_{name}" for role in noun_roles}

    def demonstratives_agree(self, tokens: list[str], labels: list[set[str]]) -> bool:
        for index, token in enumerate(tokens[:-2]):
            number = DEMONSTRATIVE_NUMBER.get(token.lower())
            if not number:
                continue
            head = index + 1
            while head < len(labels) and labels[head] & {"ADJ", "V_PART", "V_ING"}:
                if (
                    number in labels[head]
                    and head + 1 < len(labels)
                    and any(
                        tag.startswith(("V_", "BE_", "DO_", "HAVE_")) or tag == "MODAL"
                        for tag in labels[head + 1]
                    )
                ):
                    break
                head += 1
            if (
                head + 1 < len(labels)
                and labels[head] & {"N_SG", "N_MASS"}
                and number in labels[head + 1]
            ):
                head += 1
            if (
                index + 1 < head < len(labels)
                and {"N_SG", "N_PL"} & labels[head]
                and number not in labels[head]
            ):
                return False
        return True

    def nominal_ellipsis(
        self, tokens: list[str], labels: list[set[str]]
    ) -> dict[tuple[int, int], str]:
        spans: dict[tuple[int, int], str] = {}
        has_antecedent = False
        ellipsis_context = False
        words = [token.lower() for token in tokens]
        quantifiers = {
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "many",
            "few",
            "some",
            "any",
            "several",
            "both",
            "more",
            "fewer",
        }
        for index, tags in enumerate(labels):
            if "COORD" in tags and has_antecedent:
                ellipsis_context = True
            quantifier = tokens[index].lower()
            if (
                quantifier not in quantifiers
                and not tags & {"CARD_PL", "WEAK_SG", "WEAK_PL"}
                and quantifier not in MEASURE_INITIALS
            ):
                continue
            length = next(
                (
                    len(measure)
                    for measure in NOMINAL_MEASURES
                    if tuple(words[index : index + len(measure)]) == measure
                ),
                1,
            )
            span = index + length
            head = span
            while head < len(labels):
                tags_at_head = labels[head]
                if tags_at_head & {"N_SG", "N_PL", "N_MASS"}:
                    has_antecedent = True
                    break
                if not tags_at_head & {"ADJ", "V_PART", "V_ING"}:
                    break
                head += 1
            if not ellipsis_context or (
                span == index + 1 and quantifier not in quantifiers and "CARD_PL" not in tags
            ):
                continue
            if span < len(labels):
                following = labels[span]
                if not following & {"COORD", "PREP", "COMMA"} or "ADJ" in following:
                    continue
            name = "ELLIPTIC_SG" if quantifier == "one" else "ELLIPTIC_PL"
            if span == index + 1:
                labels[index] = tags | {name}
            else:
                spans[index, span] = name
        return spans

    def chart_input(self, sentence: str) -> tuple[str, list[str], dict[str, set[str]]] | None:
        tokens = tokens_for(sentence, keep_contraction=True, split_positive_clitics=True)
        labels = [self.categories(token, index) for index, token in enumerate(tokens)]
        structural_polarity = any(token.lower() == "ever" for token in tokens)
        for index, token in enumerate(tokens[1:], 1):
            if token != "'s" or not self.genitive_categories(tokens[index - 1] + "'s"):
                continue
            following_can_be_predicative = index + 1 < len(labels) and labels[index + 1] & {
                "V_PART",
                "V_ING",
                "ADJ",
                "ADVERB",
                "PREVERBAL",
                "NEG",
                "DET_SG",
                "DET_ANY",
                "DET_PL",
                "NAME",
                "OBJ",
                "LOC",
                "PREP",
                "THERE",
            }
            if not following_can_be_predicative:
                labels[index] -= {"BE_third", "HAVE_third"}

        if not (self.demonstratives_agree(tokens, labels) and articles_agree(tokens)):
            return None
        if sentence.rstrip().endswith("?"):
            for index, token in enumerate(tokens):
                if token.lower() in {"what", "which", "whose"}:
                    labels[index] = labels[index] | {"ECHO"}
        tag = auxiliary_tag(tokens) if sentence.rstrip().endswith("?") else None
        ellipses = self.nominal_ellipsis(tokens, labels)
        lexicon: dict[str, set[str]] = defaultdict(set)
        symbols = [f"{index} " for index in range(len(tokens))]
        for position, (symbol, token, categories) in enumerate(
            zip(symbols, tokens, labels, strict=True)
        ):
            following = tokens[position + 1].lower() if position + 1 < len(tokens) else ""

            categories = (
                categories
                | complement_projections(token.lower(), categories)
                | self.nominal_categories(token, categories)
            )
            categories |= predicate_projections(token.lower(), categories)
            if self.disabled != Construction.DEGREE_RESULT:
                categories |= english_degree_state(token.lower(), categories)
            if self.disabled != Construction.RESULTATIVE:
                word = token.lower()
                categories |= english_result_projections(
                    word, categories, listed=word in self.open_words or word in self.closed_words
                )
            if token.lower() in MAKE_FORMS:
                categories -= {tag for tag in categories if tag.startswith(("DOUBLE_", "CONTROL_"))}
            if token.lower() in self.open_words and "N_PL" in self.open_words[token.lower()]:
                categories |= {"ATTESTED_PLURAL"}
            if {"ADJ", "V_PAST"} <= categories and "V_PART" not in categories:
                categories = (categories - {"ADJ"}) | {"STATE_ADJ"}
            if token.lower() in COMPARATIVE_IRREGULAR or any(
                "ADJ" in self.open_words.get(stem, ())
                or (
                    stem not in self.open_words
                    and (is_productive_adjective(stem) or self.derives_negative_adjective(stem))
                )
                for stem in comparative_stems(token.lower())
            ):
                categories = categories | {"COMPARATIVE_ADJ"}
            if token.lower() in {"more", "less"}:
                categories = (categories - {"ADVERB"}) | {"DEGREE"}
            if "OBJ" in categories and (binder := OBJECT_BINDERS.get(token.lower())):
                categories.add(f"OBJECT_BINDER_{binder}")
            if {"N_SG", "N_MASS"} & categories:
                categories = categories | {"COMPOUND_MODIFIER"}

            if (
                token.lower() in {"lot"}
                and following == "of"
                and position > 0
                and tokens[position - 1].lower() == "a"
            ):
                categories -= {"N_SG", "N_SG_unknown", "COMPOUND_MODIFIER"}
            compound, bound = particle_projections(token.lower(), following, categories)
            if compound:
                span = "".join(symbols[position : position + 2])
                for category in compound:
                    lexicon[category].add(span)
            if bound:
                categories = {
                    tag
                    for tag in categories
                    if not tag.startswith(("ACTIVE_", "TRANSITIVE_", "PASSIVE_PART", "OPEN_"))
                }
            if structural_polarity:
                categories.update(
                    f"{kind}_POLAR"
                    for kind in ("ADVERB", "PREVERBAL")
                    if kind in categories or token.lower() == "ever"
                )
            if tag:
                start, pronoun, auxiliary = tag
                binders = TAG_BINDERS[pronoun]
                agreement = binders[0].partition("_")[0]
                if position < start and token.lower() in {auxiliary, TAG_CLITICS.get(auxiliary)}:
                    for category in categories & {
                        f"BE_{agreement}",
                        f"DO_{agreement}",
                        f"HAVE_{agreement}",
                        "MODAL",
                    }:
                        lexicon[f"ECHO_{category}"].add(symbol)
                if position == start:
                    span = "".join(symbols[position:])
                    for binder in binders:
                        lexicon[f"QUESTION_TAG_{binder}"].add(span)
            for category in categories:
                lexicon[category].add(symbol)
        for index in range(len(tokens) - 1):
            if tokens[index + 1] == "'s":
                for category in self.genitive_categories(tokens[index] + "'s"):
                    lexicon[category].add("".join(symbols[index : index + 2]))
            if (
                tokens[index][0].isupper()
                and tokens[index + 1][0].isupper()
                and "NAME" in (labels[index] | labels[index + 1])
                and all("DET_ANY" not in item for item in labels[index : index + 2])
                and all(token.isalpha() for token in tokens[index : index + 2])
                and any(token.lower() in self.names for token in tokens[index : index + 2])
            ):
                span = "".join(symbols[index : index + 2])
                lexicon["NAME"].add(span)
                if tokens[index + 1].lower() in {"university", "college", "institute", "school"}:
                    lexicon["NAME_inanimate"].add(span)
                else:
                    for category in self.nominal_categories(tokens[index], {"NAME"}):
                        lexicon[category].add(span)
        for (start, end), category in ellipses.items():
            lexicon[category].add("".join(symbols[start:end]))
        return "".join(symbols), tokens, lexicon

    def syntax_for(
        self, tokens: list[str], *, interrogative: bool
    ) -> tuple[dict[str, list[Rule]], str]:
        if any(token.lower() == "ever" for token in tokens):
            return self.scoped_rules, "ROOT_POLAR" if interrogative else "ROOT"
        return self.rules, "ROOT"

    def accepts(self, sentence: str) -> bool:
        chart_input = self.chart_input(sentence)
        if chart_input is None:
            return False
        text, tokens, lexicon = chart_input
        rules, root = self.syntax_for(tokens, interrogative=sentence.rstrip().endswith("?"))
        return recognize(text, rules, lexicon, root)
