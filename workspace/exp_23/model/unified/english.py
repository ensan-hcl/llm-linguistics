from collections import defaultdict
from functools import cache
from pathlib import Path

from ..bilingual.storage import read_english
from ..bilingual.text import tokens_for

LEXICAL_FILE = Path(__file__).parents[1] / "bilingual" / "en.bin"
CLOSED = {
    "FIRST": "i",
    "PRON3": "he she it one",
    "PRONP": "we you they",
    "PRON_OBJ": (
        "me him her us you them myself yourself himself herself itself ourselves "
        "yourselves themselves"
    ),
    "PRON": (
        "it we they you someone somebody something anyone anybody anything "
        "nobody nothing everybody everyone"
    ),
    "DET": "the some any no my your his her its our their",
    "DET_SG": "a an every each this that another either neither one",
    "DET_PL": "these those both many several few two three four five six seven eight nine ten",
    "POSS": "my your his her its our their",
    "GEN": "of",
    "ADP": (
        "about above across after around at before behind beside by for from in "
        "inside into near of on onto over through to under with without"
    ),
    "TIME": "yesterday today tomorrow tonight",
    "ADV": (
        "never ever always sometimes often usually still already just yet "
        "together away back up down out well there here again too"
    ),
    "DEG": "too very so quite rather pretty really completely",
    "COORD": "and but or",
    "NCOORD": "and or",
    "COMMA": ", ;",
    "COMP": "that if whether",
    "INF": "to",
    "QUANT": "several few many more less fewer most",
    "COUNT": "one two three four five six seven eight nine ten hundred",
    "BOUND": "at",
    "THAN": "than",
    "EXPLETIVE": "there",
    "RELINK": "who whom that whose which",
    "AGENT": "by",
    "WH": "who whom what which",
    "WHDET": "which what whose",
    "WHADV": "how why where when",
    "NEG": "not never",
    "MOD": "can could may might should must will would shall",
    "BE0": "be",
    "BE_PART": "been",
    "BE_ING": "being",
    "LOT": "lot",
    "BE3": "is",
    "BEP": "are",
    "BEF": "am",
    "PAST_BE": "was were",
    "DO3": "does",
    "DOP": "do",
    "DOF": "do",
    "PAST_AUX": "did",
    "HAVE0": "have",
    "HAVE_PST": "had",
    "FOCUS": "even only",
    "HAVE3": "has had",
    "HAVEP": "have had",
    "HAVEF": "have had",
    "QUESTION_AUX": (
        "is are am was were do does did have has had can could may might should "
        "must will would shall"
    ),
}
VERB_SPELLINGS = {
    "V_BASE": "_0",
    "V_SG": "_3",
    "V_PAST": "_PST",
    "V_PART": "_PART",
    "V_ING": "_ING",
}
INTRANSITIVE = frozenset(
    [
        "arrive",
        "arrived",
        "arrives",
        "arriving",
        "occur",
        "occurs",
        "occurring",
        "occurred",
        "vanish",
        "vanished",
        "vanishes",
        "disappear",
        "disappeared",
        "disappears",
        "sleep",
        "sleeps",
        "slept",
        "sleeping",
        "die",
        "died",
        "dies",
        "dying",
        "collapse",
        "collapsed",
        "collapses",
        "faint",
        "fainted",
        "smile",
        "smiled",
        "smiles",
        "sneeze",
        "sneezed",
        "laugh",
        "laughed",
        "laughs",
    ]
)
COMP_VERBS = frozenset(
    [
        "say",
        "says",
        "said",
        "think",
        "thinks",
        "thought",
        "know",
        "knows",
        "knew",
        "known",
        "believe",
        "believes",
        "believed",
        "hear",
        "heard",
        "read",
        "reads",
        "realize",
        "realized",
        "realizes",
        "tell",
        "tells",
        "told",
        "ask",
        "asks",
        "asked",
        "wonder",
        "wonders",
        "wondered",
        "hope",
        "hopes",
        "hoped",
        "expect",
        "expects",
        "expected",
        "remember",
        "remembers",
        "remembered",
        "see",
        "sees",
        "saw",
        "seen",
    ]
)
DITRANSITIVE = frozenset(
    [
        "give",
        "gives",
        "gave",
        "given",
        "giving",
        "send",
        "sends",
        "sent",
        "offer",
        "offers",
        "offered",
        "show",
        "shows",
        "showed",
        "shown",
    ]
)
MASS_FALLBACK = frozenset(
    [
        "water",
        "information",
        "money",
        "furniture",
        "rice",
        "music",
        "news",
        "advice",
        "work",
        "food",
        "air",
        "coffee",
        "tea",
        "wheat",
        "bread",
    ]
)


CONTROL_VERBS = {
    "ask",
    "asks",
    "asked",
    "persuade",
    "persuades",
    "persuaded",
    "command",
    "commands",
    "commanded",
    "tell",
    "tells",
    "told",
    "invite",
    "invited",
    "allow",
    "allowed",
    "force",
    "forced",
    "expect",
    "expected",
    "want",
    "wanted",
    "encourage",
    "encouraged",
    "convince",
    "convinced",
    "cause",
    "caused",
    "make",
    "made",
    "help",
    "helped",
    "allowing",
}
REPORT_PARTS = {"reported", "said", "claimed", "believed", "known", "thought", "observed"}


@cache
def dictionary() -> dict[str, list[str]]:
    return read_english(LEXICAL_FILE)


@cache
def closed_words() -> dict[str, set[str]]:
    result = defaultdict(set)
    for category, words in CLOSED.items():
        for word in words.split():
            result[word].add(category)
    return dict(result)


def categories(token: str, initial: bool) -> set[str]:
    word = token.lower()
    raw = set(dictionary().get(word, ()))
    closed = closed_words().get(word, set())
    tags = set(closed)
    if not closed:
        if "N_SG" in raw or ("V_BASE" in raw and word not in INTRANSITIVE):
            tags.add("NOM_SG")
        if "N_PL" in raw or ("V_SG" in raw and word not in INTRANSITIVE):
            tags.add("NOM_PL")
        if "N_MASS" in raw or word in MASS_FALLBACK:
            tags.add("NOM_MASS")
        if token[:1].isupper() and (not initial or not raw or "ATTESTED_NAME" in raw):
            tags.add("PROPER")
        if raw & {"ADJ", "STATE_ADJ"}:
            tags.add("ADJ")
        if "ADVERB" in raw or word.endswith("ly"):
            tags.add("ADV")
        if not raw and word.isalpha():
            tags.add("NOM_PL" if word.endswith("s") else "NOM_SG")
            if word.endswith(("ous", "ful", "less", "ive", "ic", "able")):
                tags.add("ADJ")
        if word.isdecimal():
            tags.add("DET_SG" if word == "1" else "DET_PL")
    if word.endswith(("'s", "s'")):
        tags.add("POSS")
    for spelling, form in VERB_SPELLINGS.items():
        if spelling not in raw:
            continue
        tags.update((f"V{form}", f"VI{form}"))
        if word not in INTRANSITIVE:
            tags.add(f"VT{form}")
        if word in COMP_VERBS:
            tags.add(f"VC{form}")
        if word in DITRANSITIVE:
            tags.add(f"VD{form}")
    if word in CONTROL_VERBS:
        for source, form in VERB_SPELLINGS.items():
            if source in raw:
                tags.add(f"CONTROL{form}")
    if "V_ING" in raw or "V_PART" in raw:
        tags.add("PART_MOD")
    if "V_PART" in raw and word in REPORT_PARTS:
        tags.add("REPORT_PART")
    return tags


def analysis(sentence: str) -> tuple[str, dict[str, set[str]]]:
    words = tokens_for(sentence, split_positive_clitics=True)
    lexicon = defaultdict(set)
    for position, token in enumerate(words):
        for category in categories(token, position == 0):
            lexicon[category].add(token + " ")
    return "".join(word + " " for word in words), dict(lexicon)
