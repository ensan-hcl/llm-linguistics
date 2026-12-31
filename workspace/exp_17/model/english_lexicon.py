from collections import defaultdict
from collections.abc import Iterator

from .storage import plural

MASS = {
    "air",
    "art",
    "bread",
    "broccoli",
    "fish",
    "travel",
    "cheese",
    "coffee",
    "food",
    "fruit",
    "furniture",
    "grass",
    "information",
    "juice",
    "milk",
    "money",
    "music",
    "rain",
    "rice",
    "sand",
    "snow",
    "tea",
    "toast",
    "traffic",
    "water",
    "weather",
    "work",
    "lunch",
    "dinner",
    "breakfast",
}


def vowel_onset(word: str) -> bool | None:
    if not word.isalpha() or word.isupper():
        return None
    word = word.lower()
    if word.startswith(("honest", "honor", "hour", "heir")):
        return True
    if word.startswith(
        (
            "one",
            "once",
            "univ",
            "unit",
            "unicyc",
            "unicorn",
            "uniform",
            "union",
            "unique",
            "usual",
            "euro",
            "use",
        )
    ):
        return False
    return word[0] in "aeiou"


def closed_classes() -> dict[str, set[str]]:
    groups = {
        "SUBJ_first": "i",
        "SUBJ_third": "he she it",
        "SUBJ_plural": "you we they",
        "OBJ": ("me you him her it us them"),
        "INDEFINITE": (
            "somebody someone something anybody anyone anything everybody everyone everything "
            "nobody no-one nothing either neither"
        ),
        "DET_SG": "a an this that each every either neither another one",
        "DET_PL": "these those many few several both two three four five six seven eight nine ten",
        "DEFINITENESS_PL": "all most",
        "ALL": "all",
        "MOST": "most",
        "MANY": "many",
        "FEW": "few",
        "A": "a",
        "CARD_PL": "two three four five six seven eight nine ten eleven twelve",
        "DEM_PL": "these those",
        "DET_ANY": "the some any no my your his her its our their",
        "COORD": "and or but",
        "CORRELATIVE_FOCUS": "only",
        "CORRELATIVE_END": "but",
        "FOCUS_ADD": "also",
        "EITHER": "either",
        "NEITHER": "neither",
        "COORD_OR": "or",
        "COORD_NOR": "nor",
        "BOTH": "both",
        "COORD_AND": "and",
        "PREP": (
            "in on at by with without to from into onto under above "
            "for of beside near about before after like"
        ),
        "LOC": "in on at by with under above beside near inside outside behind like",
        "NEG_ADVERB": "never hardly scarcely rarely seldom",
        "NONVERIDICAL_C": "if whether unless before",
        "WITHOUT": "without",
        "ONLY": "only",
        "POLARITY_ADVERB": "ever",
        "NEG_INDEFINITE": "nobody nothing",
        "PREVERBAL": (
            "always sometimes often usually rarely recently already still never just also only"
        ),
        "CLAUSE_ADVERB": (
            "today yesterday tomorrow sometimes unfortunately fortunately perhaps please"
        ),
        "SUBORD": "that if whether because although",
        "ADJUNCTION_C": "if unless because although after before since when while",
        "POLAR_C": "if whether",
        "DECLARATIVE_C": "that",
        "WH": "who whom what which where when why how",
        "WH_SUBJECT": "who what which",
        "WHDET": "what which whose",
        "WH_GAP": "who whom what which",
        "REL_SUBJECT": "that who which",
        "REL_OBJECT": "that who whom which",
        "WH_ADJUNCT": "where when why how",
        "BE_first": "am was 'm",
        "BE_third": "is was 's",
        "BE_plural": "are were 're",
        "BE_BASE": "be",
        "BE_ING": "being",
        "BE_PART": "been",
        "HAVE_first": "have had 've 'd",
        "HAVE_third": "has had 's 'd",
        "HAVE_plural": "have had 've 'd",
        "HAVE_BASE": "have",
        "DO_first": "do did",
        "DO_third": "does did",
        "DO_plural": "do did",
        "MODAL": "can could may might will would shall should must 'll 'd",
        "NO": "no",
        "ONE": "one",
        "FRONT_NEG": "never seldom rarely hardly scarcely",
        "NEG": "not n't",
        "CONTRACTED_NEG": "n't",
        "FOCUS": "only even",
        "TO": "to",
        "BY": "by",
        "FOR": "for",
        "BARE_PLACE": "school home work church bed hospital college university town prison",
        "TRANSPORT": "bus train plane car taxi boat bicycle foot",
        "THERE": "there",
        "IT": "it",
        "TIME": "last next this every",
        "TIME_UNIT": "day week month year morning afternoon evening night",
        "COMMA": ",",
        "ADVERB": "today yesterday tomorrow soon then here there again too very suddenly all most",
    }
    words: dict[str, set[str]] = defaultdict(set)
    for label, forms in groups.items():
        for form in forms.split():
            words[form].add(label)
            if label in {"PREVERBAL", "FRONT_NEG"}:
                words[form].update(("ADVERB", "PREVERBAL"))
    reflexives = {
        "first": "myself",
        "third": "herself himself itself",
        "plural": "ourselves themselves yourself yourselves",
    }
    for group, forms in reflexives.items():
        for word in forms.split():
            words[word].add(f"REFLEXIVE_{group}")
            words[word].add(f"REFLEXIVE_{word}")
    for word in ("themselves", "themself"):
        words[word].add("REFLEXIVE_THEY")
    return dict(words)


ACTION_OBJECTS = (
    "work",
    "homework",
    "housework",
    "paperwork",
    "research",
    "study",
    "test",
    "experiment",
    "job",
    "task",
    "chore",
    "laundry",
    "dishes",
    "reading",
    "writing",
    "training",
    "exercise",
    "practice",
    "assignment",
    "duty",
    "service",
    "errand",
    "favor",
    "favour",
    "damage",
    "shopping",
    "cleaning",
    "project",
    "repair",
    "review",
    "analysis",
    "revision",
    "impression",
    "business",
    "tax",
)


CONSTRUCTION_WORDS = {
    "GERUND_PREPOSITION": "about over on for without by after before",
    "IN": "in",
    "ORDER": "order",
    "CREATION_NOUN": (
        "cake lunch breakfast dinner meal sandwich snack soup tea coffee pie biscuit toast "
        "fork sign letter note memo list craft shelf chair pot dish dress garment costume display "
        "page record report schedule table plan map chart diagram drawing poster sculpture doll"
    ),
    "ACTION_NOUN": " ".join(
        sorted({form for word in ACTION_OBJECTS for form in (word, plural(word))})
    ),
    "ACTION_PRONOUN": "it so what this that which",
    "EVALUATIVE_ADJ": (
        "good bad nice normal important natural acceptable expected unsurprising noteworthy "
        "unfortunate lucky unlucky pleasant unpleasant boring weird funny cool odd probable"
    ),
    "EVALUATIVE_NOUN": "shame pity surprise relief disappointment pleasure",
    "CONTROL_ADJ": (
        "ready eager reluctant willing unwilling prepared determined anxious afraid happy glad"
    ),
    "INFINITIVAL_POLAR_C": "whether",
    "RESULT_DEGREE": "so",
    "EVALUATIVE_DEGREE": "so too very rather especially extremely quite really remarkably",
    "EVALUATIVE_WORTH": "worth",
    "CLAUSAL_PROPERTY": (
        "obvious clear apparent true false odd strange unusual surprising astonishing "
        "interesting sad disappointing worrying regrettable possible unlikely certain"
    ),
    "RAISING_ADJ": ("likely unlikely certain uncertain bound apt supposed sure soon about"),
    "TOUGH_ADJ": (
        "easy hard difficult tough impossible pleasant unpleasant interesting irritating fun "
        "dangerous ready safe boring exciting annoying enjoyable tricky challenging frustrating "
        "tiring painful "
        "uncomfortable convenient awkward satisfying demanding"
    ),
    "TOUGH_NOMINAL_HEAD": "challenge breeze nightmare pleasure delight pain nuisance",
    "TOUGH_WORK": "work",
    "EXIST_INDEFINITE": "someone somebody something anyone anybody anything nobody no-one nothing",
    "WEAK_SG": "a an another one some any no",
    "WEAK_PL": "many few several two three four five six seven eight nine ten some any no",
    "WEAK_MASS": "some any no",
    "COMPARATIVE": "more fewer less",
    "THAN": "than",
    "AT": "at",
    "BOUND": "least most",
    "LOT": "lot",
    "QUANTIFIER": "lots plenty",
    "OF": "of",
    "TURN_OUT": "out",
    "EXIST_RAISING_ADJ": "likely unlikely certain bound apt supposed soon about",
}
CONSTRUCTION_BY_WORD: dict[str, set[str]] = defaultdict(set)
for label, forms in CONSTRUCTION_WORDS.items():
    for word in forms.split():
        CONSTRUCTION_BY_WORD[word].add(label)


def inflection_stems(word: str) -> Iterator[str]:
    yield word
    for ending in ("ing", "ed", "es", "s"):
        if word.endswith(ending):
            stem = word[: -len(ending)]
            yield stem
            yield stem + "e"
            if stem.endswith("i") and ending in {"es", "ed"}:
                yield stem[:-1] + "y"
            if stem[-2:-1] == stem[-1:]:
                yield stem[:-1]


BRIDGE_PARTICLES = {
    "out": {"OUT"},
    **dict.fromkeys(
        ("without", "after", "before", "while", "by", "since", "although", "when"), {"ADJUNCT_C"}
    ),
}

DIRECTIONAL_PREPOSITIONS = {"through", "around", "against", "across", "along", "over", "under"}

POLAR_ONLY = {"ask", "investigate", "wonder"}
POLAR_PREDICATES = POLAR_ONLY | {"ascertain", "doubt", "inquire", "know"}

LEMMA_COMPLEMENT_GROUPS = {
    ("BRIDGE",): (
        "decide",
        "explain",
        "forget",
        "guess",
        "learn",
        "mention",
        "realize",
        "recall",
        "reveal",
        "say",
        "understand",
    ),
    ("BRIDGE", "BRIDGE_OUT"): ("figure",),
    ("BRIDGE", "CONTENT", "RAISE_IT", "RAISE_OBJ"): ("know",),
    ("BRIDGE", "DOUBLE"): ("tell",),
    ("BRIDGE", "PERCEIVE"): (
        "hear",
        "imagine",
        "notice",
        "remember",
        "see",
    ),
    ("BRIDGE", "RAISE_IT", "RAISE_OBJ"): (
        "believe",
        "discover",
        "expect",
        "suppose",
    ),
    ("BRIDGE", "RAISE_IT", "RAISE_OBJ", "RESULT"): ("consider",),
    ("BRIDGE", "RAISE_OBJ"): ("report",),
    ("BRIDGE", "RESULT"): ("think",),
    ("BRIDGE_OUT", "CONTENT", "DOUBLE", "PERCEIVE", "RAISE_IT", "RAISE_OBJ", "RESULT"): ("find",),
    ("CONTENT",): (
        "admit",
        "agree",
        "announce",
        "appreciate",
        "assert",
        "assume",
        "boast",
        "claim",
        "complain",
        "conceal",
        "confess",
        "deny",
        "doubt",
        "fear",
        "indicate",
        "infer",
        "investigate",
        "recognize",
        "regret",
        "request",
        "state",
        "suggest",
        "suspect",
        "wonder",
        "worry",
    ),
    ("CONTENT", "CONTROL_INFINITIVE"): ("hope",),
    ("CONTENT", "CONTROL_INFINITIVE", "DOUBLE"): ("promise",),
    ("CONTENT", "DOUBLE"): (
        "show",
        "teach",
        "wish",
    ),
    ("CONTENT", "DOUBLE", "RAISE_IT"): ("ask",),
    ("CONTENT", "PERCEIVE"): (
        "feel",
        "observe",
    ),
    ("CONTENT", "RAISE_IT", "RAISE_OBJ"): (
        "ascertain",
        "predict",
        "require",
    ),
    ("CONTENT", "RAISE_IT", "RAISE_OBJ", "RESULT"): ("judge",),
    ("CONTROL_INFINITIVE",): (
        "intend",
        "plan",
        "try",
    ),
    ("CONTROL_INFINITIVE", "DOUBLE"): ("choose",),
    ("CONTROL_INFINITIVE", "RAISE_IT", "RAISE_OBJ"): (
        "need",
        "prefer",
    ),
    ("CONTROL_INFINITIVE", "RAISE_IT", "RAISE_OBJ", "RESULT"): ("want",),
    ("DOUBLE",): (
        "advance",
        "allot",
        "assign",
        "award",
        "bake",
        "bring",
        "build",
        "buy",
        "cause",
        "charge",
        "collect",
        "cook",
        "cost",
        "deal",
        "deliver",
        "draw",
        "earn",
        "email",
        "entitle",
        "envy",
        "feed",
        "fetch",
        "fine",
        "forge",
        "forgive",
        "give",
        "grant",
        "hand",
        "impose",
        "lend",
        "mail",
        "offer",
        "owe",
        "pass",
        "pay",
        "read",
        "refuse",
        "remit",
        "reserve",
        "save",
        "send",
        "serve",
        "sing",
        "spare",
        "take",
        "throw",
        "tip",
        "trade",
        "vote",
        "wear",
        "win",
        "write",
    ),
    ("DOUBLE", "PERCEIVE", "RESULT"): ("leave",),
    ("DOUBLE", "RAISE_IT", "RAISE_OBJ"): (
        "allow",
        "order",
        "permit",
    ),
    ("DOUBLE", "RAISE_IT", "RAISE_OBJ", "RESULT"): ("declare",),
    ("DOUBLE", "RESULT"): (
        "call",
        "cut",
        "elect",
        "get",
        "make",
        "name",
        "paint",
    ),
    ("DO_ACTION",): ("do",),
    ("PERCEIVE",): (
        "anticipate",
        "catch",
        "depict",
        "envisage",
        "picture",
        "smell",
        "spot",
        "watch",
    ),
    ("PERCEIVE", "RESULT"): ("keep",),
    ("RAISE",): (
        "appear",
        "continue",
        "fail",
        "happen",
        "look",
        "manage",
        "prove",
        "remain",
        "seem",
        "tend",
        "threaten",
    ),
    ("RAISE", "RAISE_OUT"): ("turn",),
    ("RAISE_IT",): (
        "induce",
        "propose",
    ),
    ("RAISE_OBJ",): (
        "advise",
        "command",
        "compel",
        "encourage",
        "prompt",
        "urge",
    ),
    ("RESULT",): (
        "deem",
        "hold",
        "pronounce",
        "regard",
        "render",
        "wipe",
    ),
}
IRREGULAR_COMPLEMENT_GROUPS = {
    ("BRIDGE",): (
        "forgot",
        "forgotten",
        "understood",
    ),
    ("BRIDGE", "CONTENT"): ("said",),
    ("BRIDGE", "CONTENT", "DOUBLE"): ("told",),
    ("BRIDGE", "CONTENT", "PERCEIVE"): ("heard",),
    ("BRIDGE", "CONTENT", "RESULT"): ("thought",),
    ("BRIDGE", "PERCEIVE"): (
        "saw",
        "seen",
    ),
    ("BRIDGE_OUT", "CONTENT", "DOUBLE", "PERCEIVE", "RAISE_IT", "RAISE_OBJ", "RESULT"): ("found",),
    ("CONTENT",): ("asked",),
    ("CONTENT", "DOUBLE"): ("taught",),
    ("CONTENT", "PERCEIVE"): ("felt",),
    ("CONTENT", "RAISE_IT", "RAISE_OBJ"): (
        "knew",
        "known",
    ),
    ("CONTROL_INFINITIVE",): (
        "chose",
        "chosen",
    ),
    ("DOUBLE",): (
        "bought",
        "brought",
        "built",
        "dealt",
        "fed",
        "gave",
        "given",
        "lent",
        "paid",
        "read",
        "sent",
        "showed",
        "shown",
        "sung",
        "threw",
        "thrown",
        "written",
        "wrote",
    ),
    ("DOUBLE", "PERCEIVE", "RESULT"): ("left",),
    ("DOUBLE", "RESULT"): (
        "got",
        "gotten",
        "made",
    ),
    ("DO_ACTION",): (
        "did",
        "does",
        "doing",
        "done",
    ),
    ("PERCEIVE", "RESULT"): ("kept",),
    ("RESULT",): ("held",),
}

LEMMA_COMPLEMENTS = {
    word: families for families, words in LEMMA_COMPLEMENT_GROUPS.items() for word in words
}
IRREGULAR_COMPLEMENTS = {
    word: families for families, words in IRREGULAR_COMPLEMENT_GROUPS.items() for word in words
}


EXTRAPOSITION_CAUSATIVES = {
    "make",
    "force",
    "cause",
    "compel",
    "pressure",
    "ascertain",
    "show",
    "demonstrate",
    "prove",
    "find",
    "consider",
    "judge",
}


def complement_projections(word: str, categories: set[str]) -> set[str]:
    forms = {tag[2:] for tag in categories if tag.startswith("V_")}
    if not forms:
        return set()
    stems = set(inflection_stems(word))
    frames = set(IRREGULAR_COMPLEMENTS.get(word, ()))
    for stem in stems:
        frames.update(LEMMA_COMPLEMENTS.get(stem, ()))
    if stems & EXTRAPOSITION_CAUSATIVES:
        frames.add("RAISE_IT")
    if frames & {"CONTENT", "BRIDGE"}:
        if stems & POLAR_ONLY:
            frames.discard("CONTENT")
        else:
            frames.add("CONTENT")
        if stems & POLAR_PREDICATES:
            frames.add("POLAR")
    return {f"{frame}_{form}" for frame in frames for form in forms}
