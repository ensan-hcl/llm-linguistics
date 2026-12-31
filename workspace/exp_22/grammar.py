import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from llm_linguistics.chart import Rule, first_characters, index_lexicon, recognize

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
LEXICAL_INDEX = index_lexicon(LEXICON)
GROUPS = {
    "nominal": (
        "class-agreement",
        "bare-dem",
        "open-noun",
        "stacked-modifiers",
        "bare-number",
        "classifier-ellipsis",
        "quantified-genitive",
        "nominal-spatial-modifiers",
    ),
    "relative": (
        "gap-relative",
        "relative-genitive",
        "relative-drop-de",
        "shared-clause-modifiers",
    ),
    "word-order": (
        "topic",
        "optional-subject",
        "optional-object",
        "svo-only",
        "double-object",
        "aspect-give",
    ),
    "question": (
        "wh-no-ma",
        "polar-anot-a",
        "in-situ-adjunct",
        "particle-distribution",
        "locative-question",
        "focused-question",
    ),
    "ba-bei": (
        "ba-affected",
        "bei-agentless",
        "bei-locative",
        "ba-no-result",
        "bei-transitive",
        "ba-path-aspect",
    ),
    "aspect": (
        "aspect-negation",
        "progressive",
        "result-object-order",
        "experiential",
        "durative",
        "activity-duration",
    ),
    "negation": ("neg-modal", "negative-predication", "negative-existence", "negative-movement"),
    "complement": (
        "degree-complement",
        "serial",
        "reported-questions",
        "complement-scope",
        "predicate-coordination",
        "repeated-predicate",
    ),
    "adverbial": (
        "locative-final",
        "adjunct-stack",
        "after-subject-time",
        "copula-predication",
        "event-location",
        "spatial-nominal",
    ),
}
DEFAULT = ("bare-dem", "after-subject-time", "optional-subject")


@lru_cache(maxsize=512)
def chart(features: tuple[str, ...]):
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(lhs: str, *alternatives: str) -> None:
        rules[lhs].extend(tuple(rhs.split()) for rhs in alternatives)

    flags = set(features)
    add("ROOT", "S", "S @FIN")
    add("S", "NP PRED", "TOPIC S")
    add("TOPIC", "@T", "在 @PLACE")
    add("NP", "@NAME", "@WH", "NBAR", "QP", "@DEM QP")
    add("NBAR", "@N", "MODIFIER 的 @N")
    add("MODIFIER", "NP", "@A", "REL")
    add("REL", "NP VT", "VT NP", "NP VI", "NP VT NP", "VI")
    if "gap-relative" in flags:
        rules["REL"].remove(("NP", "VT", "NP"))
        rules["REL"].remove(("NP", "VI"))
        add("REL", "NP @ADV VT", "NP 在 @PLACE VT", "NP @NEG VT", "VT NP @FIN")
    add("QP", "@NUM @CL @N")
    if "class-agreement" in flags:
        rules["QP"].clear()
        add("QP", *(f"@NUM {cl} @N_{cl}" for cl in CLASSIFIER))
    if "bare-dem" in flags:
        add("NP", "@DEM @N", "@DEM @CL @N")
    if "bare-number" in flags:
        add("QP", "@NUM @N", "@NUM @CL")
    if "stacked-modifiers" in flags:
        add("NBAR", "MODIFIER 的 NBAR")
    if "relative-genitive" in flags:
        add("MODIFIER", "NP 的 @N")
    if "relative-drop-de" in flags:
        add("NBAR", "REL @N")
    if "open-noun" in flags:
        add("NP", "@PLACE 的 @N", "在 @PLACE 的 @N", "NP 和 NP")
    if "topic" in flags:
        add("TOPIC", "NP ，", "NP")
    if "optional-subject" in flags:
        add("S", "PRED")
    if "after-subject-time" in flags:
        add("PRED", "@T PRED")
    if "adjunct-stack" in flags:
        add("PRED", "@PV NP PRED", "@T @PV NP PRED")
    add("PRED", "CORE", "@ADV PRED", "@NEG CORE", "@MOD CORE", "在 @PLACE CORE")
    add("CORE", "VT NP", "VI", "@A", "@DEG @A", "是 NP", "有 NP", "VT", "BA", "BEI", "REPORT")
    add("VT", "@VT", "@VT @RES", "@VT ASP", "@VT @RES ASP")
    add("VI", "@VI", "@VI ASP")
    add("ASP", "了", "过", "着")
    add("BA", "把 NP VT", "把 NP VT NP")
    add("BEI", "被 NP VT")
    add("REPORT", "@VCOMP S")
    if "optional-object" in flags:
        add("CORE", "@VT 一 下", "@VT @RES NP NP")
    if "svo-only" in flags:
        rules["CORE"].remove(("VT",))
    if "double-object" in flags:
        add("CORE", "给 NP NP", "VT 给 NP")
    if "in-situ-adjunct" in flags:
        add("PRED", "@WHADV PRED", "@PV @WH PRED")
    if "wh-no-ma" in flags:
        add("ROOT", "NP @WHADV PRED")
    if "polar-anot-a" in flags:
        add(
            "ALTERNATIVE",
            *[f"{word} 不 {word} NP" for word in TRANSITIVE],
            *[f"{word} 不 {word}" for word in (*INTRANSITIVE, *ADJECTIVES)],
            "是不是 NP",
        )
        add("ROOT", "NP ALTERNATIVE", "ALTERNATIVE")
        add("REPORT", "@VCOMP NP ALTERNATIVE", "@VCOMP ALTERNATIVE")
    if "particle-distribution" in flags:
        rules["ROOT"].remove(("S", "@FIN"))
        add("ROOT", "S 了", "S 吗", "S 呢", "S 吧", "S 了 吗", "S 了 呢")
    if "ba-affected" in flags:
        rules["BA"] = [("把", "NP", "@VT", "@RES"), ("把", "NP", "@VT", "了")]
        add("BA", "把 NP @VT @RES ASP", "把 NP @VT 在 @PLACE", "把 NP @VT 到 @PLACE")
    if "ba-no-result" in flags:
        add("BA", "把 NP @VT 一 @VT", "把 NP @VT 给 NP")
    if "bei-agentless" in flags:
        add("BEI", "被 VT")
    if "bei-locative" in flags:
        add("BEI", "被 NP @VT 在 @PLACE", "被 NP @VT 到 @PLACE")
    if "bei-transitive" in flags:
        rules["BEI"] = [alt for alt in rules["BEI"] if alt[-1] != "VT"]
        add("BEI", "被 NP @VT @RES", "被 NP @VT 了", "被 @VT @RES", "被 @VT 了")
    if "aspect-negation" in flags:
        rules["PRED"].remove(("@NEG", "CORE"))
        add("PRED", "@NEG NONPERFECT")
        add(
            "NONPERFECT",
            "@VT NP",
            "@VT 过 NP",
            "@VT @RES NP",
            "@VI",
            "@A",
            "是 NP",
            "有 NP",
            "BA",
            "BEI",
        )
    if "progressive" in flags:
        add("PRED", "正 在 @PLACE CORE", "在 CORE")
    if "result-object-order" in flags:
        add("CORE", "@VT @RES NP 了", "@VT 得 @A")
    if "experiential" in flags:
        add("CORE", "@VT 没 @VT 过 NP", "@VI 过 一 次")
    if "durative" in flags:
        add("CORE", "@VT 着 NP", "@VI 了 @NUM 个 小时", "@VT 了 @NUM 个 小时")
    if "neg-modal" in flags:
        add("PRED", "@NEG @MOD CORE", "@MOD @NEG CORE")
    if "negative-predication" in flags:
        add("PRED", "并 @NEG CORE", "一点 也 不 @A", "不 太 @A")
    if "negative-existence" in flags:
        add("CORE", "没有 NP", "没 NP")
    if "negative-movement" in flags:
        add("PRED", "@NEG 在 @PLACE CORE", "在 @PLACE @NEG CORE")
    if "degree-complement" in flags:
        add("CORE", "@VT 得 @DEG @A", "@VI 得 @DEG @A", "VT NP 得 @DEG @A")
    if "serial" in flags:
        add("CORE", "去 @PLACE CORE", "到 @PLACE CORE", "来 @PLACE CORE")
    if "reported-questions" in flags:
        add("REPORT", "@VCOMP NP @WHADV PRED", "@VCOMP NP 是不是 NP", "问 NP S")
    if "complement-scope" in flags:
        add("REPORT", "@VCOMP NP @T PRED", "@VCOMP @T S")
    if "locative-final" in flags:
        add("CORE", "@VI 在 @PLACE", "@VT NP 在 @PLACE", "@VT 在 @PLACE")
    if "copula-predication" in flags:
        add("CORE", "是 @A 的", "是 @DEG @A 的", "是 @T CORE 的")
    if "classifier-ellipsis" in flags:
        add("NP", "@DEM @CL")
    if "quantified-genitive" in flags:
        add("NP", "MODIFIER 的 QP", "NP 的 @DEM QP")
    if "locative-question" in flags:
        add("PRED", "在 哪儿 CORE", "在 哪里 CORE")
    if "focused-question" in flags:
        add("CORE", "是 @WH PRED 的", "是 NP 在 @WH PRED 的")
    if "ba-path-aspect" in flags:
        add(
            "BA",
            "把 NP @VT 在 @PLACE ASP",
            "把 NP @VT 到 @PLACE ASP",
            "把 NP @VT 到 @PLACE 去 了",
            "把 NP @VT 到 @PLACE 来 了",
        )
    if "aspect-give" in flags:
        add("CORE", "给 NP NP", "给 ASP NP NP")
    if "predicate-coordination" in flags:
        add("S", "S ， 然后 S")
        add("PRED", "PRED ， 再 PRED", "一边 PRED 一边 PRED", "PRED ， 然后 PRED")
    if "spatial-nominal" in flags:
        add("NP", "NP SPATIAL")
        add("SPATIAL", "里", "外面", "里面", "附近", "前面")
        add("PRED", "在 @PLACE SPATIAL CORE")
        add("TOPIC", "@PLACE SPATIAL")
    if "event-location" in flags:
        rules["PRED"].remove(("在", "@PLACE", "CORE"))
        add("PRED", "在 @PLACE LOCAL_CORE")
        non_motion = [word for word in INTRANSITIVE if word not in {"到达", "回来", "离开", "出发"}]
        add("LOCAL_VI", *non_motion, *(f"{word} ASP" for word in non_motion))
        add("LOCAL_VERB", *non_motion)
        renamed = {"VI": "LOCAL_VI", "@VI": "LOCAL_VERB"}
        rules["LOCAL_CORE"] = [
            tuple(renamed.get(symbol, symbol) for symbol in alternative)
            for alternative in rules["CORE"]
        ]
    if "shared-clause-modifiers" in flags:
        modifier_heads = {"@ADV", "@NEG", "@MOD", "@PV", "@T", "在", "正"}
        modifiers = [
            alternative
            for alternative in rules["PRED"]
            if len(alternative) > 1
            and alternative[0] in modifier_heads
            and alternative[-1] in {"PRED", "CORE"}
        ]
        rules["PRED"] = [rhs for rhs in rules["PRED"] if rhs not in modifiers]
        rules["CLAUSE_MODIFIER"].extend(dict.fromkeys(rhs[:-1] for rhs in modifiers))
        add("PRED", "CLAUSE_MODIFIER PRED")
        rules["REL"].clear()
        add("REL", "NP PRED", "NP HEADLESS_PRED", "HEADLESS_PRED NP", "VI")
        add("HEADLESS_PRED", "VT", "CLAUSE_MODIFIER HEADLESS_PRED")
    if "activity-duration" in flags:
        rules["CORE"] = [rhs for rhs in rules["CORE"] if rhs != ("@VI", "了", "@NUM", "个", "小时")]
        add("CORE", "ACTIVITY 了 @NUM 个 小时")
        add(
            "ACTIVITY",
            *(word for word in INTRANSITIVE if word not in {"回来", "出发", "到达", "出现"}),
        )
    if "nominal-spatial-modifiers" in flags:
        add("LOCATIVE_NOMINAL", "@PLACE 里", "@PLACE 里面", "@PLACE 外面")
        add("NP", "LOCATIVE_NOMINAL NP", "LOCATIVE_NOMINAL 的 NP")
        add("PRED", "在 LOCATIVE_NOMINAL PRED")
    if "repeated-predicate" in flags:
        add("CORE", "等 NP", "等 得 DEGREE_STATE", "@VT NP 得 DEGREE_STATE")
        add("DEGREE_STATE", "@DEG @A", "有点 着急", "很 认真")
        add("PRED", "PRED ， V_FOLLOWUP")
        add("V_FOLLOWUP", "等 得 DEGREE_STATE", "@VT 得 DEGREE_STATE")
    return dict(rules), first_characters(rules, LEXICON)


@lru_cache(maxsize=300_000)
def structural(features: tuple[str, ...], text: str) -> bool:
    surface = text.strip().rstrip("。？！?!")
    if not surface:
        return False
    rules, first = chart(features)
    if (
        "wh-no-ma" in features
        and surface.endswith("吗")
        and any(marker in surface for marker in (*LEXICON["WH"], *LEXICON["WHADV"], "哪"))
        and not any(verb in surface for verb in LEXICON["VCOMP"])
    ):
        return False
    if "polar-anot-a" in features and surface.endswith("吗"):
        echoes = (
            "是不是",
            *(f"{word}不{word}" for word in (*TRANSITIVE, *INTRANSITIVE, *ADJECTIVES)),
        )
        for echo in echoes:
            prefix, marker, _ = surface.partition(echo)
            if marker and not any(verb in prefix for verb in LEXICON["VCOMP"]):
                return False
    return recognize(surface, rules, LEXICON, "ROOT", first, LEXICAL_INDEX)


class Grammar:
    def __init__(self) -> None:
        path = Path(__file__).with_name("fit.json")
        if path.exists():
            fit = json.loads(path.read_text(encoding="utf-8"))
            self.features = tuple(fit["features"])
            self.repairs = frozenset(fit["repairs"])
        else:
            self.features = tuple(sorted(DEFAULT))
            self.repairs = frozenset()

    def accepts(self, text: str) -> bool:
        return structural(self.features, text) ^ (text in self.repairs)
