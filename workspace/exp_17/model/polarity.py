import re
from enum import IntFlag

from .english import tokens_for
from .frames import JA_CASE_BOUNDARY
from .text import is_japanese, japanese_analysis_text


class License(IntFlag):
    NEGATIVE = 1
    QUESTION = 2
    RESTRICTIVE = 4
    IRREALIS = 8
    NONVERIDICAL = 16


STRONG = License.NEGATIVE | License.QUESTION | License.RESTRICTIVE | License.NONVERIDICAL
WEAK = STRONG | License.IRREALIS
FINITE = {
    "am",
    "is",
    "are",
    "was",
    "were",
    "do",
    "does",
    "did",
    "has",
    "have",
    "had",
    "can",
    "could",
    "will",
    "would",
    "should",
    "may",
    "might",
    "must",
}
NEGATORS = {"not", "never", "hardly", "scarcely", "rarely", "seldom", "fail", "failed", "fails"}
RESTRICTORS = {"no", "nobody", "nothing", "neither", "only", "few"}
IRREALIS = {
    "can",
    "could",
    "may",
    "might",
    "should",
    "must",
    "if",
    "whether",
    "unless",
    "before",
    "without",
    "want",
    "wanted",
    "wants",
    "doubt",
    "doubted",
}
FREE_CHOICE = {"any", "anybody", "anyone", "anything", "anywhere"}
EN_SUBORDINATE_LICENSORS = {"if", "unless", "whether", "before"}
EN_SUBORDINATE_EDGES = {",", ";", "but", "then"}
JA_WH = re.compile(
    r"(?:(?:誰|だれ|何|なに)(?:に|を|へ|と|から)?|(?:どこ|何処)(?:に|へ|から))も(?![がの])"
)
JA_STRONG = re.compile(
    r"(?<![かし])しか(?![けっしりな])|二度と|決して|ちっとも|少しも|[一1](?:度|回|言|人|つ|個|円|歩|滴|文|枚|本|冊)も(?![がの])"
)
JA_NEG = re.compile(
    r"ない|なかっ|なく|ません|ぬ(?:$|[。！？、])|ず(?:$|[。！？、])|まい|無い|ダメ|駄目|禁止|るな(?:と|[。！、]|$)"
)
JA_LOWER_SUBJECT = re.compile(r"^(?:[一-龯ァ-ヿー]{1,12}|[ぁ-ん]{1,10})が")


JA_EMBEDDED_WH = re.compile(
    r"^(?:なぜ|いつ|どう)[^、。！？]*?か(?=知|分か|わか|聞|確かめ|覚え|調べ|思|考|言)"
)
JA_NEGATIVE_REPORT = re.compile(r"と(?:思わ|考え|言わ)(?:ない|なかっ|なけれ)")
JA_NEGATED_EVENT = re.compile(r"ことが(?:ない|なかっ|無い|ありません|できな)")


def is_licensed(requirements: list[tuple[License, License]]) -> bool:
    return all(required & offered for required, offered in requirements)


def is_restrictive(words: list[str]) -> bool:
    return any(
        word in RESTRICTORS and not (word == "few" and i and words[i - 1] == "a")
        for i, word in enumerate(words)
    )


def english_requirements(text: str) -> list[tuple[License, License]]:
    words = [token.lower() for token in tokens_for(text)]
    question = License.QUESTION if text.rstrip().endswith("?") else License(0)
    requirements = []
    for index, word in enumerate(words):
        if word not in FREE_CHOICE and word != "ever":
            continue
        prefix = words[:index]
        scope = prefix[
            max(
                (
                    i
                    for i, token in enumerate(prefix)
                    if token in {";", "but", "although", "whereas"}
                ),
                default=0,
            ) :
        ]
        environment = question
        if word == "ever":
            finite = max((i for i, token in enumerate(prefix) if token in FINITE), default=0)
            if NEGATORS.intersection(prefix[finite:]):
                environment |= License.NEGATIVE
            boundary = next(
                (
                    i
                    for i, token in enumerate(prefix[1:], 1)
                    if token in {"that", "who", "which", "whom", "of"}
                ),
                len(prefix),
            )
            if is_restrictive(prefix[: min(4, boundary)]):
                environment |= License.RESTRICTIVE
            clause_start = max(
                (i + 1 for i, token in enumerate(prefix) if token in EN_SUBORDINATE_EDGES),
                default=0,
            )
            subordinate_licensor = EN_SUBORDINATE_LICENSORS.intersection(prefix[clause_start:])
            if subordinate_licensor or prefix[-1:] == ["without"]:
                environment |= License.NONVERIDICAL
            requirements.append((STRONG, environment))
        else:
            if NEGATORS.intersection(scope):
                environment |= License.NEGATIVE
            if is_restrictive(scope):
                environment |= License.RESTRICTIVE
            if IRREALIS.intersection([*scope, *words[index + 1 : index + 9]]):
                environment |= License.IRREALIS
            requirements.append((WEAK, environment))
    return requirements


def japanese_requirements(text: str) -> list[tuple[License, License]]:
    text = japanese_analysis_text(text)
    requirements = []
    for pattern, required in ((JA_WH, STRONG), (JA_STRONG, License.NEGATIVE)):
        for match in pattern.finditer(text):
            tail = text[match.end() :]
            local = JA_CASE_BOUNDARY.split(tail.replace("、", ""), maxsplit=1)[0]
            environment = License(0)
            if pattern is JA_WH and (question := JA_EMBEDDED_WH.match(local)):
                local = local[question.end() :]
            # An overt embedded subject leaves room for the item to be a matrix argument.
            enclosing = re.split(r"[。！？「」]", tail, maxsplit=1)[0]
            if (
                JA_NEG.search(local)
                or JA_NEGATED_EVENT.search(enclosing)
                or (
                    pattern is JA_WH
                    and (
                        JA_NEGATIVE_REPORT.search(enclosing)
                        or (JA_LOWER_SUBJECT.match(local) and JA_NEG.search(enclosing))
                    )
                )
            ):
                environment |= License.NEGATIVE
            if ("ものか" in local or ("も" in local and "なさい" in local)) and pattern is JA_WH:
                environment |= License.QUESTION
            requirements.append((required, environment))
    return requirements


def licenses_polarity(text: str) -> bool:
    requirements = japanese_requirements(text) if is_japanese(text) else english_requirements(text)
    return is_licensed(requirements)
