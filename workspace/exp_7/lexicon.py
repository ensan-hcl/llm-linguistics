from collections import defaultdict

NOUNS = [
    "key",
    "cabinet",
    "label",
    "bottle",
    "editor",
    "assistant",
    "report",
    "reviewer",
    "intern",
    "letter",
    "article",
    "camera",
    "window",
    "door",
    "teacher",
    "boy",
    "girl",
    "book",
    "student",
    "doctor",
    "nurse",
    "table",
    "box",
    "colleague",
    "author",
    "mechanic",
    "artist",
    "manager",
    "journalist",
    "detective",
    "lawyer",
    "witness",
    "librarian",
    "cyclist",
    "guard",
    "shelf",
    "garden",
    "invoice",
    "recipe",
    "printer",
    "manuscript",
    "patient",
    "neighbor",
    "child",
    "person",
    "mouse",
]
IRREGULAR_PLURALS = {"child": "children", "person": "people", "mouse": "mice", "shelf": "shelves"}
ADJECTIVES = [
    "missing",
    "dirty",
    "clean",
    "open",
    "shut",
    "ready",
    "tired",
    "safe",
    "happy",
    "quiet",
    "late",
    "clear",
    "new",
    "old",
    "careful",
]
PREPOSITIONS = [
    "on",
    "under",
    "beside",
    "near",
    "behind",
    "with",
    "in",
    "around",
    "between",
    "by",
    "from",
    "to",
    "at",
]
DETERMINERS = {
    "DET_COMMON": {"the", "some", "all", "my", "her", "their"},
    "DET_sg": {"this", "that", "each", "every"},
    "DET_INDEFINITE": {"a", "an"},
    "DET_pl": {"these", "those", "both"},
}
NAMES = ["alice", "ben", "clara", "dan", "emma", "frank", "grace", "henry", "iris", "jack"]
VERBS = {
    "VI": "work laugh smile arrive sleep leave wait return run speak walk sing disappear rest",
    "VT": (
        "read see find check review send open clean fix like call leave inspect photograph visit "
        "finish write repair examine greet help follow collect notice invite watch hire borrow "
        "contain"
    ),
    "VC": "say think claim know believe report hear remember promise admit guess",
    "VQ": "know hear remember",
}
IRREGULAR_FORMS = {
    # Past, past participle, and progressive.
    "sleep": ("slept", "slept", "sleeping"),
    "leave": ("left", "left", "leaving"),
    "run": ("ran", "run", "running"),
    "speak": ("spoke", "spoken", "speaking"),
    "sing": ("sang", "sung", "singing"),
    "read": ("read", "read", "reading"),
    "see": ("saw", "seen", "seeing"),
    "find": ("found", "found", "finding"),
    "send": ("sent", "sent", "sending"),
    "write": ("wrote", "written", "writing"),
    "say": ("said", "said", "saying"),
    "think": ("thought", "thought", "thinking"),
    "know": ("knew", "known", "knowing"),
    "hear": ("heard", "heard", "hearing"),
    "admit": ("admitted", "admitted", "admitting"),
}


def inflect_plural(word: str) -> str:
    if word.endswith(("s", "x", "z", "sh", "ch")):
        return word + "es"
    if word.endswith("y") and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + "s"


def verb_forms(lemma: str) -> dict[str, str]:
    past = lemma + "d" if lemma.endswith("e") else lemma + "ed"
    stem = lemma[:-1] if lemma.endswith("e") and not lemma.endswith("ee") else lemma
    past, participle, progressive = IRREGULAR_FORMS.get(lemma, (past, past, stem + "ing"))
    return dict(base=lemma, sg=inflect_plural(lemma), past=past, part=participle, ing=progressive)


def entries() -> dict[str, set[str]]:
    lexicon: dict[str, set[str]] = defaultdict(set)
    for lemma in NOUNS:
        lexicon["N_sg"].add(lemma)
        lexicon["N_pl"].add(IRREGULAR_PLURALS.get(lemma, inflect_plural(lemma)))
    for role, lemmas in VERBS.items():
        for lemma in lemmas.split():
            for form, word in verb_forms(lemma).items():
                lexicon[f"{role}_{form}"].add(word)
    lexicon.update(
        ADJ=set(ADJECTIVES),
        PREP=set(PREPOSITIONS),
        **DETERMINERS,
        NAME=set(NAMES),
        SUBJ_sg={"he", "she", "it"},
        SUBJ_pl={"you", "we", "they"},
        OBJ={"me", "you", "him", "her", "it", "us", "them"},
        MODAL={"can", "could", "will", "would", "may", "might", "should", "must"},
        WH_PRONOUN={"who", "what"},
        POLAR_COMP={"whether", "if"},
    )
    return dict(lexicon)
