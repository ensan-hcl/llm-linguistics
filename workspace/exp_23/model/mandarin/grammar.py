from collections import defaultdict
from functools import cache, lru_cache

from llm_linguistics.chart import Rule, first_characters, index_lexicon, recognize

from ..bilingual.polarity import License, is_licensed
from ..realization import realize
from .lexicon import (
    ADJECTIVES,
    CLASSIFIER,
    INTRANSITIVE,
    NAMES,
    NUMBER,
    OBJECTS,
    PEOPLE,
    PLACES,
    TIMES,
    TRANSITIVE,
)

LEXICON = {
    "NAME": NAMES,
    "N": (*PEOPLE, *OBJECTS, *PLACES),
    "T": TIMES,
    "VT": TRANSITIVE,
    "VI": INTRANSITIVE,
    "A": ADJECTIVES,
    "NUM": NUMBER,
    "CL": tuple(CLASSIFIER),
    "RES": ("完", "好", "清楚", "错", "干净", "到", "出来", "走", "起来"),
    "ADV": ("已经", "正在", "一直", "也", "都", "常常", "还", "又", "再", "先", "才", "只"),
    "DEG": ("很", "真", "太", "挺", "更", "非常", "比较"),
    "MOD": ("能", "会", "想", "应该", "可以", "要", "愿意", "必须"),
    "FIN": ("了", "吗", "呢", "吧"),
    "NEG": ("不", "没", "没有"),
    "DEM": ("这", "那", "哪"),
    "WH": ("谁", "什么", "哪儿", "哪里"),
    "WHADV": ("为什么", "怎么", "什么时候"),
    "VCOMP": ("说", "觉得", "知道", "发现", "问", "以为", "听说"),
    "PV": ("给", "跟", "对", "向", "从", "在"),
    "PLACE": PLACES,
    **{f"N_{classifier}": nouns for classifier, nouns in CLASSIFIER.items()},
}


def echo_forms(stems, suffix="", *, joiner=" "):
    return tuple(realize(word, "不", word, suffix, joiner=joiner)[0] for word in stems)


LEXICAL_INDEX = index_lexicon(LEXICON)


@cache
def chart():
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(lhs: str, *alternatives: str) -> None:
        rules[lhs].extend(tuple(rhs.split()) for rhs in alternatives)

    add("ROOT", *realize("S", ("", "@FIN")))
    add("S", "NP PRED", "TOPIC S")
    add("TOPIC", "@T", "在 @PLACE")
    add("NP", "@NAME", "@WH", "NBAR", "QP", "@DEM QP")
    add("NBAR", "@N", "MODIFIER 的 @N")
    add("MODIFIER", "NP", "@A", "REL")
    add("QP", *(f"@NUM {cl} @N_{cl}" for cl in CLASSIFIER))
    add("NP", "@DEM @N", "@DEM @CL @N")
    add("NP", "@PLACE 的 @N", "在 @PLACE 的 @N", "NP 和 NP")
    add("TOPIC", "NP ，", "NP")
    add("S", "PRED")
    add("PRED", *realize(("", "@T"), "@PV", "NP", "PRED"))
    add("PRED", "CORE", "@ADV PRED", "@NEG CORE", "@MOD CORE", "在 @PLACE CORE")
    add("CORE", "VT NP", "VI", "@A", "@DEG @A", "是 NP", "有 NP", "VT", "BA", "BEI", "REPORT")
    for aspect in ("", "ASP"):
        add("VT", *realize("@VT", ("", "@RES"), aspect))
    add("VI", *realize("@VI", ("", "ASP")))
    add("ASP", "了", "过", "着")
    add("BEI", "被 NP VT")
    add("REPORT", "@VCOMP S")
    add("ROOT", "NP @WHADV PRED")
    add(
        "ALTERNATIVE",
        *echo_forms(TRANSITIVE, "NP"),
        *echo_forms((*INTRANSITIVE, *ADJECTIVES)),
        "是不是 NP",
    )
    add("ROOT", "NP ALTERNATIVE", "ALTERNATIVE")
    add("REPORT", "@VCOMP NP ALTERNATIVE", "@VCOMP ALTERNATIVE")
    add("BA", "把 NP @VT @RES", "把 NP @VT 了")
    add("BA", "把 NP @VT @RES ASP", "把 NP @VT 在 @PLACE", "把 NP @VT 到 @PLACE")
    add("PRED", "正 在 @PLACE CORE", "在 CORE")
    add("CORE", "@VT 得 @DEG @A", "@VI 得 @DEG @A", "VT NP 得 @DEG @A")
    add("CORE", *realize(("去", "到", "来"), "@PLACE", "CORE"))
    add("NP", "@DEM @CL")
    add(
        "BA",
        "把 NP @VT 在 @PLACE ASP",
        "把 NP @VT 到 @PLACE ASP",
        "把 NP @VT 到 @PLACE 去 了",
        "把 NP @VT 到 @PLACE 来 了",
    )
    add("CORE", "给 NP NP", "给 ASP NP NP")
    add("S", "S ， 然后 S")
    add("PRED", "PRED ， 再 PRED", "一边 PRED 一边 PRED", "PRED ， 然后 PRED")
    modifier_heads = {"@ADV", "@NEG", "@MOD", "@PV", "@T", "在", "正"}
    modifiers = [
        alternative
        for alternative in rules["PRED"]
        if len(alternative) > 1
        and alternative[0] in modifier_heads
        and (alternative[-1] in {"PRED", "CORE"})
    ]
    rules["PRED"] = [rhs for rhs in rules["PRED"] if rhs not in modifiers]
    rules["CLAUSE_MODIFIER"].extend(dict.fromkeys(rhs[:-1] for rhs in modifiers))
    add("PRED", "CLAUSE_MODIFIER PRED")
    add("REL", "NP PRED", "NP HEADLESS_PRED", "HEADLESS_PRED NP", "VI")
    add("HEADLESS_PRED", "VT", "CLAUSE_MODIFIER HEADLESS_PRED")
    rules["CORE"] = [rhs for rhs in rules["CORE"] if rhs != ("@VI", "了", "@NUM", "个", "小时")]
    add("CORE", "ACTIVITY 了 @NUM 个 小时")
    add(
        "ACTIVITY", *(word for word in INTRANSITIVE if word not in {"回来", "出发", "到达", "出现"})
    )
    add("LOCATIVE_NOMINAL", *realize("@PLACE", ("里", "里面", "外面")))
    add("NP", "LOCATIVE_NOMINAL NP", "LOCATIVE_NOMINAL 的 NP")
    add("PRED", "在 LOCATIVE_NOMINAL PRED")
    add("CORE", "等 NP", "等 得 DEGREE_STATE", "@VT NP 得 DEGREE_STATE")
    add("DEGREE_STATE", "@DEG @A", "有点 着急", "很 认真")
    add("PRED", "PRED ， V_FOLLOWUP")
    add("V_FOLLOWUP", "等 得 DEGREE_STATE", "@VT 得 DEGREE_STATE")
    return (dict(rules), first_characters(rules, LEXICON))


ECHO_QUESTIONS = (
    "是不是",
    *echo_forms((*TRANSITIVE, *INTRANSITIVE, *ADJECTIVES), joiner=""),
)


def question_requirements(surface: str):
    if not surface.endswith("吗"):
        return
    scopes = (
        [surface]
        if any(marker in surface for marker in (*LEXICON["WH"], *LEXICON["WHADV"], "哪"))
        else []
    )
    for echo in ECHO_QUESTIONS:
        left, marker, _ = surface.partition(echo)
        if marker:
            scopes.append(left)
    for scope in scopes:
        offered = (
            License.EMBEDDED if any(verb in scope for verb in LEXICON["VCOMP"]) else License(0)
        )
        yield License.EMBEDDED, offered


@lru_cache(maxsize=300000)
def structural(text: str) -> bool:
    surface = text.strip().rstrip("。？！?!")
    if not surface or not is_licensed(question_requirements(surface)):
        return False
    rules, first = chart()
    return recognize(surface, rules, LEXICON, "ROOT", first, LEXICAL_INDEX)
