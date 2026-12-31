import re
from enum import IntFlag

from llm_linguistics.chart import Rule

from .frames import JA_CASE_BOUNDARY
from .text import is_japanese, japanese_analysis_text, tokens_for


class License(IntFlag):
    NEGATIVE = 1
    QUESTION = 2
    RESTRICTIVE = 4
    IRREALIS = 8
    NONVERIDICAL = 16


STRONG = License.NEGATIVE | License.QUESTION | License.RESTRICTIVE | License.NONVERIDICAL
WEAK = STRONG | License.IRREALIS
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
JA_WH = re.compile(
    r"(?:(?:誰|だれ|何|なに)(?:に|を|へ|と|から)?|(?:どこ|何処)(?:に|へ|から))も(?![がの])"
)
JA_STRONG = re.compile(
    r"(?<![かし])しか(?![けっしりな])|二度と|決して|ちっとも|少しも|[一1](?:度|回|言|人|つ|個|円|歩|滴|文|枚|本|冊)も(?![がの])"
)
JA_NEG = re.compile(
    r"(?<![危幼少汚拙])(?:ない|なかっ|なく)|ません|ぬ(?:$|[。！？、])"
    r"|ず(?:$|[。！？、])|まい|無い|ダメ|駄目|禁止|るな(?:と|[。！、]|$)"
)
JA_ADVERSATIVE_EDGE = re.compile(
    r"(?:(?<=た)|(?<=る)|(?<=く)|(?<=う)|(?<=ない)|(?<=です)|(?<=ます))"
    r"(?:が(?![わらりるれろ])|けれども?|けど|一方で)"
)
JA_LOWER_SUBJECT = re.compile(r"^(?:[一-龯ァ-ヿー]{1,12}|[ぁ-ん]{1,10})が")


JA_EMBEDDED_WH = re.compile(
    r"^(?:なぜ|いつ|どう)[^、。！？]*?か(?=知|分か|わか|聞|確かめ|覚え|調べ|思|考|言)"
)
JA_NEGATIVE_REPORT = re.compile(r"と(?:思わ|考え|言わ)(?:ない|なかっ|なけれ)")
JA_EVENT_NOMINAL_NEGATION = re.compile(
    r"(?:こと|経験)[がは](?:(?:[一-龯ァ-ヿー]{1,10}まで(?:は)?|今(?:まで)?|全く|まだ|ほとんど|実は|一切))?"
    r"(?:ない|なかっ|無い|ありません|できな)"
)


ADNOMINAL_SCOPE_START = re.compile(
    r"^(?P<predicate>(?:[一-龯ァ-ヿーぁ-ん]{1,14}[がをにで]){0,2}"
    r"(?:書|読|聞|見|食べ|作|買|飲|行|話|言|拾|撮|借|描|会)"
    r"[ぁ-ん]{0,5}(?:た|だ|[るうくぐすつぬぶむ]|ない|なかった))"
    r"(?:[一-龯ァ-ヿー]{1,12}|子ども|こども)[がは]"
)
NEGATIVE_EVENT_MATRIX = re.compile(
    r"^(?:(?:今朝|昨日|今日|明日|昼|夕方|朝|夜|週末)(?:に|は|まで)?"
    r"|まだ|すぐ|もう|とうとう|ずっと)?"
    r"(?:帰|眠|走|寝|行|死|着|来|出発し|休|座|居|い)"
    r"[ぁ-ん]{0,7}(?:ない|なかった|ません|ませんでした)(?=$|[。！？、よねか])"
)
OVERT_PROPOSITION_BOUNDARY = re.compile(
    r"(?P<finite_end>[るうくぐすつぬぶむた]|ない|なかった)\s*と(?:は|も)?"
    r"(?=(?:[一-龯ァ-ヿー]{1,12}に(?:言|話|語|伝|述)|喜|悲|驚))"
)


BARE_WH_SUBJECT_OR_GOAL = re.compile(r"(?:誰|だれ)(?:から|が|に|を|へ)(?!(?:も|か|でも|とは))")
WH_CLAUSE_LICENSOR = re.compile(
    r"(?:か[をが]?(?=[一-龯ァ-ヿー])|かどうか|(?:て|で)も|たって|と(?:聞|尋|問)|[？?」])"
)
NEGATIVE_FOCUS_PREDICATE = re.compile(r"[ぁ-ん一-龯]も(?:していな|しなかっ|しませ|せず)")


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
        if word not in FREE_CHOICE:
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
    for wh in BARE_WH_SUBJECT_OR_GOAL.finditer(text):
        remainder = text[wh.end() :]
        if (
            NEGATIVE_FOCUS_PREDICATE.search(remainder)
            and not WH_CLAUSE_LICENSOR.search(remainder)
            and not re.search(r"[一-龯ァ-ヿー]{1,14}(?:[。！？])?$", remainder)
        ):
            requirements.append((License.QUESTION, License(0)))
    for pattern, required in ((JA_WH, STRONG), (JA_STRONG, License.NEGATIVE)):
        for match in pattern.finditer(text):
            tail = JA_ADVERSATIVE_EDGE.split(text[match.end() :], maxsplit=1)[0]
            if (relative := ADNOMINAL_SCOPE_START.match(tail)) and NEGATIVE_EVENT_MATRIX.match(
                tail[relative.end() :]
            ):
                tail = relative["predicate"]
            if boundary := OVERT_PROPOSITION_BOUNDARY.search(tail):
                tail = tail[: boundary.end("finite_end")]
            local = JA_CASE_BOUNDARY.split(tail.replace("、", ""), maxsplit=1)[0]
            environment = License(0)
            if pattern is JA_WH and (question := JA_EMBEDDED_WH.match(local)):
                local = local[question.end() :]
            # An overt embedded subject leaves room for the item to be a matrix argument.
            enclosing = re.split(r"[。！？「」]", tail, maxsplit=1)[0]
            if (
                JA_NEG.search(local)
                or JA_EVENT_NOMINAL_NEGATION.search(enclosing)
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


POLARITY_TRANSPARENT = {
    "AFTER_OBJECT",
    "TAIL",
    "OBJECT_TAIL",
    "POSSESS_TAIL",
    "DO_TAIL",
    "MAKE_COMPLEMENT",
    "BCOMP",
    "RESULT_STATE",
    "BARE",
    "PROGRESSIVE",
    "PARTICIPLE",
    "PERFECT",
    "INFINITIVE",
    "GAP_BARE",
    "GAP_PART",
    "GAP_PROGRESSIVE",
    "GAP_COPULAR_COMPLEMENT",
    "GAP_ADJECTIVAL_COMPLEMENT",
    "CONTENT",
    "POLAR_CONTENT",
    "GAP_CONTENT",
    "GAP_CLAUSE",
    "GAP_TAIL",
    "STRANDED",
    "MOTION_GAP_TAIL",
    "END_ADVERBS",
    "ADJUNCT_PROGRESSIVE",
}
POLARITY_ADVERBS = {"@ADVERB", "@PREVERBAL"}


def project_english_polarity(rules: dict[str, list[Rule]]) -> None:
    transparent = {
        head
        for head in rules
        if head.partition("_BOUND_")[0] in POLARITY_TRANSPARENT
        or head.startswith(("PRED_", "GAP_PRED_", "INV_GAP"))
        or head in {"ROOT", "CLAUSE", "SIMPLE", "QUESTION"}
    }
    renamed = {head: f"{head}_POLAR" for head in transparent | POLARITY_ADVERBS}

    def polarize(rhs: Rule) -> Rule:
        return tuple(renamed.get(symbol, symbol) for symbol in rhs)

    for head in sorted(transparent):
        rules[renamed[head]] = [polarize(rhs) for rhs in rules[head]]

    for head in tuple(rules):
        if head.endswith("_POLAR"):
            continue
        if head.startswith(("PRED_", "GAP_PRED_", "INV_GAP")) or head == "QUESTION":
            for rhs in tuple(rules[head]):
                if "@NEG" in rhs or "@CONTRACTED_NEG" in rhs:
                    rules[head].append(polarize(rhs))
                if rhs[:1] == ("@PREVERBAL",) and rhs[1] in renamed:
                    rules[head].append(("@NEG_ADVERB", renamed[rhs[1]]))
        if head == "SIMPLE":
            for rhs in tuple(rules[head]):
                if len(rhs) == 2 and rhs[0].startswith("SUBJ_") and rhs[1] in renamed:
                    rules[head].append(("@ONLY", rhs[0], renamed[rhs[1]]))
                    subject = rhs[0]
                    if subject.startswith(("SUBJ_third", "SUBJ_plural")):
                        noun_phrase = subject.replace("SUBJ_third", "NP_SG", 1).replace(
                            "SUBJ_plural", "NP_PL", 1
                        )
                        rules[head].append((f"{noun_phrase}_RESTRICTIVE", renamed[rhs[1]]))
        if head.startswith("AFTER_OBJECT") and head in renamed:
            rules[head].append(("@WITHOUT", "PROGRESSIVE_POLAR", head))
        if head.startswith(
            ("BARE_BOUND_", "PROGRESSIVE_BOUND_", "PARTICIPLE_BOUND_", "BCOMP_BOUND_", "GAP_BARE")
        ):
            for rhs in tuple(rules[head]):
                if rhs[:1] == ("@PREVERBAL",) and rhs[1] in renamed:
                    rules[head].append(("@NEG_ADVERB", renamed[rhs[1]]))

    for head in tuple(rules):
        if head == "NP_PL" or head.startswith("NP_SG"):
            branches: list[Rule] = []
            plural = head == "NP_PL"
            determiners = ("@NO",) if plural else ("@NO", "@NEITHER")
            for rhs in rules[head]:
                if rhs[0] in {"@DET_ANY", "@DET_SG", "@DET_PL"}:
                    branches.extend((determiner, *rhs[1:]) for determiner in determiners)
                    if plural:
                        branches.append(("@FEW", *rhs[1:]))
                if rhs[0] == "POSSESSIVE_DETERMINER":
                    branches.append(("@NO", "@GENITIVE", *rhs[1:]))
                if rhs[0] == head:
                    branches.append((f"{head}_RESTRICTIVE", *rhs[1:]))
                if rhs[0] == "@INDEFINITE":
                    branches.append(("@NEG_INDEFINITE",))
            rules[f"{head}_RESTRICTIVE"] = branches
    for head in tuple(rules):
        if head.startswith(("POLAR_CONTENT", "CONTENT")) and not head.endswith("_POLAR"):
            rules[head].append(("@POLAR_C", "CLAUSE_POLAR"))

    rules["ROOT"].append(("@FRONT_NEG", "QUESTION_POLAR"))
    rules["CLAUSE"].append(("@NONVERIDICAL_C", "CLAUSE_POLAR", "@COMMA", "SIMPLE"))
    rules["CLOSED_ADJUNCT"].extend(
        [
            ("@NONVERIDICAL_C", "CLAUSE_POLAR"),
            ("@NONVERIDICAL_C", "ADJUNCT_PROGRESSIVE_POLAR"),
        ]
    )
    rules["AFTER_OBJECT"].append(("@NONVERIDICAL_C", "CLAUSE_POLAR"))
