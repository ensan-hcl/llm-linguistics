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
    "VI": (
        "work laugh smile arrive sleep leave wait return run speak walk sing disappear "
        "rest read repair write"
    ),
    "VT": (
        "read see find check review send open clean fix like call leave inspect photograph visit "
        "finish write repair examine greet help follow collect notice invite watch hire borrow "
        "contain cross give hand have know lend recognize understand"
    ),
    "VC": "say think claim know believe report hear remember promise admit guess",
    "VQ": "know hear remember wonder",
    "DIT": "give hand lend read send write",
    "OBJECT_BARE": "hear let make see",
    "RAISE": "appear seem",
    "RESULT": "get make",
    "REFLEXIVE_RESULT": "wash wipe",
    "SMALL_CLAUSE": "consider find",
    "PERCEPTION": "hear see watch",
    "GERUND": "avoid enjoy finish",
    "OBJECT_TO": "ask expect like persuade want",
    "SUBJECT_TO": "hope try want",
    "PATH_VERB": "run walk",
    "STATE_PERCEPTION": "feel look sound",
    "PLACEMENT": "place put",
    "QUOTER": "report say",
    "TELL": "tell",
    "APPEARANCE": "look seem sound",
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
    "do": ("did", "done", "doing"),
    "feel": ("felt", "felt", "feeling"),
    "get": ("got", "gotten", "getting"),
    "give": ("gave", "given", "giving"),
    "have": ("had", "had", "having"),
    "lend": ("lent", "lent", "lending"),
    "let": ("let", "let", "letting"),
    "make": ("made", "made", "making"),
    "put": ("put", "put", "putting"),
    "tell": ("told", "told", "telling"),
    "try": ("tried", "tried", "trying"),
    "understand": ("understood", "understood", "understanding"),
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
    return dict(
        base=lemma,
        sg={"do": "does", "have": "has"}.get(lemma, inflect_plural(lemma)),
        past=past,
        part=participle,
        ing=progressive,
    )


CONTRACTIONS = {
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
ADDITIONAL_CLASSES = {
    "POLAR_PRONOUN": "anybody anyone anything",
    "WH_ADVERB": "how when where why",
    "TO_ADJ": "happy ready",
    "MASS": "advice equipment furniture information water",
    "PARTITIVE_sg": "group pair set",
    "COLLECTIVE": "committee family team",
    "SYNTHETIC_COMPARATIVE": "older quieter taller younger",
    "ANALYTIC_COMPARATIVE": "careful ready tired",
    "EXTRAPOSITION_ADJ": "clear obvious surprising",
    "FRONTED_NEGATIVE": "never rarely seldom",
    "NEGATIVE_ADVERB": "hardly never seldom",
    "TOUGH_ADJ": "difficult easy hard",
    "PLACEMENT_PREP": "behind beside in inside on under",
    "CARDINAL_PL": "10 2 3 4 5 five four ten three two",
    "TIME_UNIT_PL": "days hours minutes",
    "NEGATIVE_PRONOUN": "nobody nothing",
    "TEMPORAL_LINK": "after when while",
    "TEMPORAL_NPI_LINK": "before until",
}


def entries() -> dict[str, set[str]]:
    lex = {key: set(words.split()) for key, words in ADDITIONAL_CLASSES.items()}
    lex.update({key: set(words) for key, words in DETERMINERS.items()})
    lex["DET_pl"].add("many")
    for category, lemmas in VERBS.items():
        for lemma in lemmas.split():
            for form, word in verb_forms(lemma).items():
                lex.setdefault(f"{category}_{form}", set()).add(word)

    paths = {"bridge", "hill", "path", "road"}
    partitives = lex["PARTITIVE_sg"]
    invariant = {"deer", "fish", "sheep"}
    nouns = set(NOUNS) | paths | partitives | lex["COLLECTIVE"]
    lex.update(
        N_sg=nouns | invariant | {"european", "university", "honor", "hour"},
        N_pl={IRREGULAR_PLURALS.get(noun, inflect_plural(noun)) for noun in nouns}
        | invariant
        | {"scissors", "trousers", "glasses"},
        PATH_NOUN=paths | {inflect_plural(noun) for noun in paths},
        PARTITIVE_pl={inflect_plural(noun) for noun in partitives},
        ADJ=set(ADJECTIVES)
        | {"dry", "european", "honest", "loud", "one-year-old", "soft", "tall", "useful", "young"}
        | lex["EXTRAPOSITION_ADJ"]
        | lex["TOUGH_ADJ"],
        PREP=set(PREPOSITIONS),
        NAME=set(NAMES),
        SUBJ_sg={"he", "she", "it"},
        SUBJ_pl={"you", "we", "they"},
        OBJ={"me", "you", "him", "her", "it", "us", "them"},
        MODAL={"can", "could", "will", "would", "may", "might", "should", "must"},
        WH_PRONOUN={"who", "what"},
        POLAR_COMP={"whether", "if"},
    )
    lex["NEG_MODAL"] = {CONTRACTIONS[word] for word in CONTRACTIONS.keys() & lex["MODAL"]}
    # Match article choice to the licensed onset classes.
    for category, eligible, vowels in (
        ("N_sg", lex["N_sg"], {word for word in nouns if word[0] in "aeiou"} | {"hour", "honor"}),
        (
            "ADJ",
            set(ADJECTIVES) | {"honest", "european", "one-year-old", "loud", "soft"},
            {"old", "open", "honest"},
        ),
    ):
        lex[f"{category}_vowel"] = vowels
        lex[f"{category}_consonant"] = eligible - vowels
    return lex
