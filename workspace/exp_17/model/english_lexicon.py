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
    if word.startswith(("one", "once", "univ", "unit", "usual", "euro", "use")):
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
        "PREVERBAL": (
            "always sometimes often usually rarely recently already still never just also only ever"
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
        "BE_first": "am was",
        "BE_third": "is was",
        "BE_plural": "are were",
        "BE_BASE": "be",
        "BE_ING": "being",
        "BE_PART": "been",
        "HAVE_first": "have had",
        "HAVE_third": "has had",
        "HAVE_plural": "have had",
        "HAVE_BASE": "have",
        "DO_first": "do did",
        "DO_third": "does did",
        "DO_plural": "do did",
        "MODAL": "can could may might will would shall should must",
        "NO": "no",
        "ONE": "one",
        "FRONT_NEG": "never seldom rarely hardly scarcely",
        "NEG": "not n't",
        "CONTRACTED_NEG": "n't",
        "FOCUS": "only even",
        "TO": "to",
        "BY": "by",
        "BARE_PLACE": "school home work church bed hospital college university town prison",
        "TRANSPORT": "bus train plane car taxi boat bicycle foot",
        "THERE": "there",
        "IT": "it",
        "IT_IS": "it's",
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
    "ACTION_NOUN": " ".join(
        sorted({form for word in ACTION_OBJECTS for form in (word, plural(word))})
    ),
    "ACTION_PRONOUN": "it so what this that which",
    "EVALUATIVE_ADJ": (
        "good bad nice normal important natural acceptable expected unsurprising noteworthy "
        "unfortunate lucky unlucky pleasant unpleasant boring weird funny cool odd probable"
    ),
    "EVALUATIVE_NOUN": "shame pity surprise relief disappointment pleasure",
    "EVALUATIVE_DEGREE": "so too very rather especially extremely quite really remarkably",
    "EVALUATIVE_WORTH": "worth",
    "CLAUSAL_PROPERTY": (
        "obvious clear apparent true false odd strange unusual surprising astonishing "
        "interesting sad disappointing worrying regrettable possible unlikely certain"
    ),
    "RAISING_ADJ": (
        "likely unlikely certain uncertain bound apt supposed sure ready prepared eager soon about"
    ),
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

EXIST_RAISING = frozenset(
    [
        "appear",
        "seem",
        "happen",
        "prove",
        "turn",
        "manage",
        "tend",
        "continue",
        "remain",
        "fail",
        "look",
        "threaten",
    ]
)
EVALUATIVE_RAISING = {
    "allow",
    "ascertain",
    "believe",
    "consider",
    "declare",
    "discover",
    "expect",
    "find",
    "judge",
    "know",
    "need",
    "prefer",
    "require",
    "suppose",
    "want",
}
EXIST_RAISING_OBJECT = (
    EVALUATIVE_RAISING
    | {"encourage", "report", "urge", "predict"}
    | {"advise", "command", "compel", "order", "permit", "prompt"}
)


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


BRIDGE_STEMS = {
    "believe",
    "consider",
    "decide",
    "discover",
    "expect",
    "explain",
    "figure",
    "forget",
    "guess",
    "hear",
    "imagine",
    "know",
    "learn",
    "mention",
    "notice",
    "realize",
    "recall",
    "remember",
    "report",
    "reveal",
    "say",
    "see",
    "suppose",
    "tell",
    "think",
    "understand",
}
BRIDGE_IRREGULAR = {
    "thought",
    "forgot",
    "forgotten",
    "heard",
    "said",
    "saw",
    "seen",
    "told",
    "understood",
}


BRIDGE_PARTICLES = {
    "out": {"OUT"},
    **dict.fromkeys(
        ("without", "after", "before", "while", "by", "since", "although", "when"), {"ADJUNCT_C"}
    ),
}

DIRECTIONAL_PREPOSITIONS = {"through", "around", "against", "across", "along", "over", "under"}

DOUBLE_OBJECT_GOVERNORS = frozenset(
    [
        "award",
        "ask",
        "bake",
        "bring",
        "build",
        "buy",
        "call",
        "cause",
        "charge",
        "choose",
        "cook",
        "cost",
        "cut",
        "deal",
        "declare",
        "elect",
        "email",
        "envy",
        "feed",
        "fetch",
        "find",
        "fine",
        "forge",
        "get",
        "give",
        "grant",
        "hand",
        "lend",
        "leave",
        "make",
        "name",
        "offer",
        "owe",
        "paint",
        "pass",
        "pay",
        "promise",
        "teach",
        "read",
        "refuse",
        "remit",
        "save",
        "send",
        "serve",
        "show",
        "sing",
        "spare",
        "tell",
        "throw",
        "tip",
        "trade",
        "vote",
        "wish",
        "write",
        "allot",
        "assign",
        "permit",
        "allow",
        "entitle",
        "advance",
        "collect",
        "deliver",
        "draw",
        "earn",
        "forgive",
        "impose",
        "mail",
        "order",
        "reserve",
        "take",
        "wear",
        "win",
    ]
)
DOUBLE_OBJECT_IRREGULAR = frozenset(
    [
        "bought",
        "brought",
        "built",
        "dealt",
        "fed",
        "found",
        "gave",
        "got",
        "gotten",
        "left",
        "lent",
        "made",
        "read",
        "sent",
        "shown",
        "showed",
        "sung",
        "taught",
        "threw",
        "thrown",
        "told",
        "wrote",
        "written",
        "given",
        "paid",
    ]
)


SMALL_PREDICATION_GOVERNORS = frozenset(
    [
        "anticipate",
        "catch",
        "depict",
        "envisage",
        "feel",
        "find",
        "hear",
        "imagine",
        "keep",
        "leave",
        "notice",
        "observe",
        "picture",
        "remember",
        "see",
        "smell",
        "spot",
        "watch",
    ]
)
SMALL_PREDICATION_IRREGULAR = {"felt", "found", "heard", "kept", "left", "saw", "seen"}


CONTENT_EXTRA = frozenset(
    [
        "admit",
        "agree",
        "announce",
        "appreciate",
        "ascertain",
        "assert",
        "assume",
        "ask",
        "boast",
        "claim",
        "complain",
        "conceal",
        "confess",
        "deny",
        "doubt",
        "fear",
        "feel",
        "find",
        "hope",
        "indicate",
        "infer",
        "investigate",
        "judge",
        "know",
        "observe",
        "predict",
        "promise",
        "recognize",
        "regret",
        "request",
        "require",
        "show",
        "state",
        "suggest",
        "suspect",
        "teach",
        "wish",
        "wonder",
        "worry",
    ]
)
CONTENT_IRREGULAR = {
    "asked",
    "felt",
    "found",
    "heard",
    "knew",
    "known",
    "said",
    "taught",
    "thought",
    "told",
}
POLAR_ONLY = {"ask", "investigate", "wonder"}
POLAR_PREDICATES = POLAR_ONLY | {"ascertain", "doubt", "inquire", "know"}


COMPLEMENT_GOVERNORS = {
    "RAISE": (EXIST_RAISING, frozenset()),
    "RAISE_OBJ": (EXIST_RAISING_OBJECT, {"found", "known", "knew"}),
    "RAISE_OUT": ({"turn"}, frozenset()),
    "CONTROL_INFINITIVE": (
        {"try", "hope", "plan", "intend", "want", "need", "prefer", "choose", "promise"},
        {"chose", "chosen"},
    ),
    "DO_ACTION": ({"do"}, {"did", "done", "doing", "does"}),
    "RAISE_IT": (
        EVALUATIVE_RAISING | {"ask", "induce", "order", "permit", "propose", "predict"},
        {"found", "known", "knew"},
    ),
    "BRIDGE": (BRIDGE_STEMS, BRIDGE_IRREGULAR),
    "BRIDGE_OUT": ({"find", "figure"}, {"found"}),
    "DOUBLE": (DOUBLE_OBJECT_GOVERNORS, DOUBLE_OBJECT_IRREGULAR),
    "RESULT": (
        {
            "call",
            "consider",
            "cut",
            "deem",
            "declare",
            "elect",
            "find",
            "get",
            "hold",
            "judge",
            "keep",
            "leave",
            "make",
            "name",
            "paint",
            "pronounce",
            "render",
            "regard",
            "think",
            "want",
            "wipe",
        },
        {"found", "got", "gotten", "held", "kept", "left", "made", "thought"},
    ),
    "PERCEIVE": (SMALL_PREDICATION_GOVERNORS, SMALL_PREDICATION_IRREGULAR),
}


def complement_projections(word: str, categories: set[str]) -> set[str]:
    forms = {tag[2:] for tag in categories if tag.startswith("V_")}
    if not forms:
        return set()
    stems = set(inflection_stems(word))
    frames = {
        frame
        for frame, (regular, irregular) in COMPLEMENT_GOVERNORS.items()
        if stems & regular or word in irregular
    }
    if stems & CONTENT_EXTRA or word in CONTENT_IRREGULAR or "BRIDGE" in frames:
        if not stems & POLAR_ONLY:
            frames.add("CONTENT")
        if stems & POLAR_PREDICATES:
            frames.add("POLAR")
    return {f"{frame}_{form}" for frame in frames for form in forms}
