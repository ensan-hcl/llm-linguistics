import re
from collections.abc import Iterator
from itertools import pairwise
from unicodedata import normalize

JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]")
ENGLISH_TOKENS = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[^\w\s]")
JAPANESE_CLAUSE_END = re.compile(r"[、。？！]|(?:ので|のに|けれど(?:も)?|と(?=[言思聞答]))")
JAPANESE_NEGATIVE = re.compile(r"ない|なかっ|ません|なく|ず(?:$|[、。])")
JAPANESE_POLAR = re.compile(
    r"誰(?:に|を|から)?も|何(?:に|を)?も|しか(?!し|な)|決して|一度も|少しも"
)

ENGLISH_CLASSES = {
    "one": "i me my myself",
    "we": "we us our ourselves",
    "you": "you your yourself yourselves",
    "male": "he him his himself",
    "female": "she her hers herself",
    "thing": "it its itself",
    "many": "they them their themselves",
    "det": "the a an this that these those",
    "quant": (
        "some any every each all no neither either most many much few several another more less"
    ),
    "aux": (
        "am is are was were be been being have has had do does did can could may might "
        "will would shall should must"
    ),
    "prep": (
        "of to at in on over under before after without with from for by near about inside "
        "beside into through across during around behind as against between until"
    ),
    "link": "that which who whom whose what how where when whether if because since while although",
    "join": "and or but nor yet",
    "operator": "not never hardly only rarely scarcely ever already often just",
    "indefinite": "nobody somebody anybody everybody nothing something anything everything",
    "there": "there here",
}
ENGLISH_TAGS = {word: tag for tag, words in ENGLISH_CLASSES.items() for word in words.split()}
NEGATIVE = {
    "not",
    "never",
    "hardly",
    "neither",
    "scarcely",
    "rarely",
    "no",
    "nobody",
    "nothing",
    "without",
}
POLAR = {"ever", "any", "anyone", "anybody", "anything", "anywhere"}
DEMONSTRATIVE_NUMBER = {
    "a": "sg",
    "an": "sg",
    "this": "sg",
    "that": "sg",
    "these": "pl",
    "those": "pl",
}
VERB_NUMBER = dict.fromkeys(("is", "was", "has", "does"), "sg") | dict.fromkeys(
    ("are", "were", "have", "do"), "pl"
)
CLAUSE_LINKS = {"but", "although", "because", "whereas", "unless", "while", "that", ",", ";"}
IRREGULAR_PLURAL = {"people", "men", "women", "children", "feet", "teeth", "mice", "geese"}

EDIT_GROUPS = {
    "en": (
        ("am", "is", "are"),
        ("was", "were"),
        ("do", "does", "did"),
        ("has", "have", "had"),
        ("this", "these", "that", "those"),
        ("a", "an", "the"),
        ("himself", "herself", "itself", "themselves"),
        ("who", "whom", "which", "that"),
        ("any", "some", "no"),
        ("of", "to", "in", "on", "at", "for", "with"),
    ),
    "ja": (
        ("が", "を", "に", "で", "へ", "と", "の", "は", "も"),
        ("い", "く", "な", "に"),
        ("た", "て", "だ", "で"),
        ("る", "れ", "り"),
    ),
}


def language_of(text: str) -> str:
    return "ja" if JAPANESE.search(text) else "en"


def surface_units(text: str, language: str) -> tuple[str, ...]:
    text = normalize("NFKC", text)
    if language == "ja":
        return tuple("".join(text.split()).translate(str.maketrans(",?!", "、？！")))
    result = []
    for match in ENGLISH_TOKENS.finditer(text.replace("’", "'")):
        word = match[0].lower()
        if word.endswith("n't"):
            auxiliary = word[:-3]
            result.extend(
                ({"ca": "can", "wo": "will", "sha": "shall"}.get(auxiliary, auxiliary), "not")
            )
        else:
            result.append(word)
    return tuple(result)


def english_shape(word: str) -> str:
    if (tag := ENGLISH_TAGS.get(word)) is not None:
        return tag
    if not word[:1].isalnum():
        return word
    if word.isdecimal():
        return "num"
    if word.endswith("'s"):
        return "gen"
    if word.endswith("ing"):
        return "ing"
    if word.endswith(("ed", "ly")):
        return word[-2:]
    if word.endswith("s") and not word.endswith(("ss", "us", "sis")):
        return "s"
    if word.endswith(("ous", "ful", "less", "able", "ive", "ic")):
        return "property"
    return "word"


def japanese_shape(char: str) -> str:
    if "一" <= char <= "龯":
        return "漢"
    if "ァ" <= char <= "ヿ":
        return "カ"
    if char.isdecimal():
        return "数"
    return char


def representations(units: tuple[str, ...], language: str) -> tuple[tuple[str, ...], ...]:
    if language == "ja":
        return units, tuple(map(japanese_shape, units))
    shapes = tuple(map(english_shape, units))
    anchored = tuple(
        word if word in ENGLISH_TAGS else shape for word, shape in zip(units, shapes, strict=True)
    )
    return units, shapes, anchored


def widths(lane: int, language: str) -> range:
    if language == "ja":
        return range(2, 5) if lane == 0 else range(2, 6)
    return range(1, 4) if lane == 0 else range(2, 6)


def local_signal(language: str, lane: int, window: tuple[str, ...]) -> str:
    return f"{language}{lane}:" + " ".join(window)


def local_signals(units: tuple[str, ...], language: str) -> Iterator[str]:
    for lane, stream in enumerate(representations(units, language)):
        padded = ("^", *stream, "$")
        for width in widths(lane, language):
            for start in range(len(padded) - width + 1):
                window = padded[start : start + width]
                if window[0] == "^" and window[-1] == "$":
                    continue
                if lane == 0 and len(stream) <= width:
                    continue
                yield local_signal(language, lane, window)


def english_links(units: tuple[str, ...]) -> Iterator[str]:
    words = set(units)
    if words & POLAR:
        last_polar = max(i for i, word in enumerate(units) if word in POLAR)
        preceding = units[:last_polar]
        earlier = set(preceding)
        boundary = max((i for i, word in enumerate(preceding) if word in CLAUSE_LINKS), default=-1)
        local = set(preceding[boundary + 1 :])
        yield f"en:polarity:{bool(earlier & NEGATIVE)}:{bool(local & NEGATIVE)}"
        open_context = bool(words & {"?", "if", "can", "whether", "without", "only"})
        yield f"en:polarity_context:{open_context}"
        yield f"en:polarity_position:{units[last_polar]}:{last_polar == len(units) - 2}"
    for i, word in enumerate(units):
        if word in DEMONSTRATIVE_NUMBER:
            for offset in range(1, min(4, len(units) - i)):
                following = units[i + offset]
                if following in ENGLISH_TAGS or not following.isalpha():
                    break
                plural = english_shape(following) == "s" or following in IRREGULAR_PLURAL
                yield f"en:nominal:{DEMONSTRATIVE_NUMBER[word]}:{offset}:{plural}"
        if word in VERB_NUMBER and i:
            head = units[i - 1]
            yield f"en:finite:{VERB_NUMBER[word]}:{english_shape(head)}"
        if word.endswith(("self", "selves")):
            types = {
                english_shape(w)
                for w in units[:i]
                if english_shape(w) in {"male", "female", "thing", "many", "one", "we", "you"}
            }
            yield f"en:reflexive:{word}:{english_shape(word) in types}:{len(types)}"


def japanese_links(units: tuple[str, ...]) -> Iterator[str]:
    text = "".join(units)
    for clause in JAPANESE_CLAUSE_END.split(text):
        roles = [
            right
            for left, right in pairwise(clause)
            if right in "がをにはへ" and japanese_shape(left) in {"漢", "カ"}
        ]
        for left, right in pairwise(roles):
            yield f"ja:role_pair:{left}{right}"
        for role in set(roles):
            yield f"ja:role_count:{role}:{min(roles.count(role), 3)}"
        if polar := JAPANESE_POLAR.search(clause):
            local = clause[polar.end() :]
            yield f"ja:polarity:{bool(JAPANESE_NEGATIVE.search(local))}"
    if text:
        yield f"ja:edge:{japanese_shape(text[-1])}"


def signals(units: tuple[str, ...], language: str) -> set[str]:
    links = english_links(units) if language == "en" else japanese_links(units)
    return set(local_signals(units, language)).union(
        links, {f"{language}:length:{min(len(units) // 5, 8)}"}
    )


def edit_choices(units: tuple[str, ...], language: str) -> Iterator[tuple[int, str]]:
    for position, unit in enumerate(units):
        if (
            language == "ja"
            and position
            and not (japanese_shape(units[position - 1]) in {"漢", "カ"} or unit in "いくなにたて")
        ):
            continue
        for group in EDIT_GROUPS[language]:
            if unit in group:
                for alternative in group:
                    if alternative != unit:
                        yield position, alternative
