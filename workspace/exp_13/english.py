import json
import lzma
import re
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

from llm_linguistics.chart import Rule, recognize

TOKEN = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[^\w\s]")
AGREEMENT = ("first", "third", "plural")
MASS = {
    "air",
    "bread",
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
CONTROL = {"help", "let", "make", "have", "see", "hear", "watch", "feel"}
LINKING = {"become", "fall", "feel", "get", "grow", "look", "remain", "seem", "sound", "stay"}


def vowel_onset(word: str) -> bool | None:
    if not word.isalpha() or word.isupper():
        return None
    word = word.lower()
    if word.startswith(("honest", "honor", "hour", "heir")):
        return True
    if word.startswith(("one", "once", "univ", "unit", "usual", "euro", "use")):
        return False
    return word[0] in "aeiou"


def build_rules() -> dict[str, list[Rule]]:
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(head: str, *alternatives: str) -> None:
        rules[head].extend(tuple(alt.split()) for alt in alternatives)

    add("ROOT", "CLAUSE", "QUESTION", "COMMAND", "@CLAUSE_ADVERB ROOT")
    add("CLAUSE", "SIMPLE", "CLAUSE @COORD SIMPLE", "PP @COMMA SIMPLE")
    add("SIMPLE", "@THERE @BE_third NP_SG", "@THERE @BE_plural NP_PL")
    add("QUESTION", "@WH QUESTION", "@WHDET SINGULAR QUESTION", "@WHDET PLURAL QUESTION")
    add(
        "QUESTION",
        "@WH_SUBJECT PRED_third",
        "@WH_SUBJECT PRED_plural",
        "@WHDET SINGULAR PRED_third",
        "@WHDET PLURAL PRED_plural",
    )
    add("COMMAND", "BARE", "@DO_plural @NEG BARE")
    add("SINGULAR", "@N_SG", "@ADJ SINGULAR")
    add("PLURAL", "@N_PL", "@ADJ PLURAL")
    add("MASS", "@N_MASS", "@ADJ MASS")
    add(
        "NP_SG",
        "@DET_SG SINGULAR",
        "@DET_ANY SINGULAR",
        "@NAME",
        "MASS",
        "@DET_ANY MASS",
        "NP_SG PP",
    )
    add(
        "NP_PL",
        "PLURAL",
        "@DET_PL PLURAL",
        "@CARD_PL PLURAL",
        "@DET_ANY PLURAL",
        "@DET_ANY @CARD_PL PLURAL",
        "@DEM_PL @CARD_PL PLURAL",
        "NP_PL PP",
    )
    add("SUBJ_first", "@SUBJ_first")
    add("SUBJ_third", "@SUBJ_third", "NP_SG")
    add("SUBJ_plural", "@SUBJ_plural", "NP_PL", "CONJ_NP @COORD CONJ_NP")
    add("CONJ_NP", "NP_SG", "NP_PL", "@SUBJ_first", "@SUBJ_third", "@SUBJ_plural")
    add("OBJECT", "NP_SG", "NP_PL", "@OBJ", "OBJECT PP", "OBJECT @COORD OBJECT")
    add("PP", "@PREP OBJECT", "@PREP @BARE_PLACE", "@BY @TRANSPORT")
    add("LOC_PP", "@LOC OBJECT", "@LOC @BARE_PLACE")
    add("END_ADVERBS", "@ADVERB", "@ADVERB END_ADVERBS")
    add("TAIL", "", "OBJECT TAIL", "PP TAIL", "END_ADVERBS", "@TIME @TIME_UNIT TAIL")
    add("TAIL", "@SUBORD CLAUSE", "CLAUSE", "EMBED", "INFINITIVE")
    add("BCOMP", "@ADJ", "OBJECT", "LOC_PP", "PROGRESSIVE", "PARTICIPLE")
    add("BCOMP", "@ADVERB BCOMP", "BCOMP PP", "BCOMP @ADVERB")
    add("BARE", "@V_BASE TAIL", "@CONTROL_BASE OBJECT BARE", "@ADVERB BARE", "@BE_BASE BCOMP")
    add("BARE", "@HAVE_BASE PERFECT")
    add("INFINITIVE", "@TO BARE")
    add("PROGRESSIVE", "@V_ING TAIL", "@BE_ING BCOMP")
    add("PARTICIPLE", "@V_PART TAIL", "@BE_PART BCOMP")
    add("PERFECT", "PARTICIPLE", "@ADVERB PERFECT")
    add("EMBED", "@WH SIMPLE")
    for group in AGREEMENT:
        subject = f"SUBJ_{group}"
        head = f"PRED_{group}"
        suffix = "SG" if group == "third" else "BASE"
        add("SIMPLE", f"{subject} {head}")
        add("EMBED", f"@WH {subject} @BE_{group}")
        add(
            head,
            f"@V_{suffix} TAIL",
            "@V_PAST TAIL",
            f"@CONTROL_{suffix} OBJECT BARE",
            "@CONTROL_PAST OBJECT BARE",
            f"@LINK_{suffix} BCOMP",
            "@LINK_PAST BCOMP",
            f"@PREVERBAL {head}",
            f"@BE_{group} BCOMP",
            f"@BE_{group} @NEG BCOMP",
            f"@HAVE_{group} PERFECT",
            f"@HAVE_{group} @NEG PERFECT",
            f"@DO_{group} BARE",
            f"@DO_{group} @NEG BARE",
            "@MODAL BARE",
            "@MODAL @NEG BARE",
            f"{head} @COORD {head}",
        )
        add(
            "QUESTION",
            f"@BE_{group} {subject} BCOMP",
            f"@BE_{group} {subject}",
            f"@HAVE_{group} {subject} PERFECT",
            f"@DO_{group} {subject} BARE",
            f"@MODAL {subject} BARE",
        )
    return dict(rules)


def closed_classes() -> dict[str, set[str]]:
    groups = {
        "SUBJ_first": "i",
        "SUBJ_third": "he she it",
        "SUBJ_plural": "you we they",
        "OBJ": (
            "me you him her it us them myself yourself himself herself itself ourselves themselves"
        ),
        "DET_SG": "a an this that each every either neither another one",
        "DET_PL": "these those many few several both two three four five six seven eight nine ten",
        "CARD_PL": "two three four five six seven eight nine ten eleven twelve",
        "DEM_PL": "these those",
        "DET_ANY": "the some any no my your his her its our their",
        "COORD": "and or but",
        "PREP": (
            "in on at by with without to from into onto under above "
            "for of beside near about before after like"
        ),
        "LOC": "in on at by with under above beside near inside outside behind like",
        "PREVERBAL": (
            "always sometimes often usually rarely recently already still never just also only"
        ),
        "CLAUSE_ADVERB": (
            "today yesterday tomorrow sometimes unfortunately fortunately perhaps please"
        ),
        "SUBORD": "that if whether because although",
        "WH": "who whom what which where when why how",
        "WH_SUBJECT": "who what which",
        "WHDET": "what which whose",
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
        "NEG": "not",
        "TO": "to",
        "BY": "by",
        "BARE_PLACE": "school home work church bed hospital college university town prison",
        "TRANSPORT": "bus train plane car taxi boat bicycle foot",
        "THERE": "there",
        "TIME": "last next this every",
        "TIME_UNIT": "day week month year morning afternoon evening night",
        "COMMA": ",",
        "ADVERB": "today yesterday tomorrow soon then here there again too very suddenly",
    }
    words: dict[str, set[str]] = defaultdict(set)
    for label, forms in groups.items():
        for form in forms.split():
            words[form].add(label)
            if label == "PREVERBAL":
                words[form].add("ADVERB")
    return dict(words)


class English:
    def __init__(self, path: Path) -> None:
        self.open = json.loads(lzma.decompress(path.read_bytes()))
        self.closed = closed_classes()
        self.rules = build_rules()

    def categories(self, token: str, position: int) -> set[str]:
        word = token.lower()
        if word in self.closed:
            tags = self.closed[word]
            if word in {"have", "has", "had", "do", "does", "did", "like"}:
                return tags | set(self.open.get(word, ()))
            return tags | ({"N_SG"} if {"TIME_UNIT", "BARE_PLACE", "TRANSPORT"} & tags else set())
        if token.isdecimal():
            return {"DET_SG"} if int(token) == 1 else {"DET_PL", "CARD_PL"}
        if not word[0].isalpha():
            return set()
        tags = set(self.open.get(word, ()))
        if word in MASS:
            tags.add("N_MASS")
        if token[0].isupper() and (position or not tags):
            tags.add("NAME")
        if not tags:
            tags.add("N_PL" if word.endswith("s") else "N_SG")
            if word.endswith("ly"):
                tags.add("ADVERB")
            elif word.endswith(("ous", "ful", "less", "able", "ive", "ic")):
                tags.add("ADJ")
        return tags

    def accepts(self, sentence: str) -> bool:
        normalized = sentence.strip().rstrip(".?!").replace("’", "'")
        words = TOKEN.findall(normalized)
        tokens = []
        for token in words:
            word = token.lower()
            if word.endswith("n't"):
                auxiliary = {"ca": "can", "wo": "will", "sha": "shall"}.get(word[:-3], word[:-3])
                tokens.extend((auxiliary, "not"))
            else:
                tokens.append(token)
        for article, following in pairwise(tokens):
            if article.lower() in {"a", "an"}:
                onset = vowel_onset(following)
                if onset is not None and onset != (article.lower() == "an"):
                    return False
        lexicon: dict[str, set[str]] = defaultdict(set)
        surface = []
        for i, token in enumerate(tokens):
            symbol = f"{i} "
            surface.append(symbol)
            for label in self.categories(token, i):
                lexicon[label].add(symbol)
        return recognize("".join(surface), self.rules, lexicon)
