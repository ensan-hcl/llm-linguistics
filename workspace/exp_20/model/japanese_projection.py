import re
from collections import defaultdict
from functools import cache
from itertools import combinations

from llm_linguistics.chart import Derivation, Rule, derive, recognize

from .japanese import I_PROPERTIES, NA_PROPERTIES
from .text import japanese_clause_text
from .xbar import Projection, Side, add_projection, projection_rules

CASE_MARKERS = {
    "NOM": ("が",),
    "TOPIC": ("は",),
    "FOCUS": ("も",),
    "OBJ": ("を",),
    "PATH": ("を",),
    "GOAL": ("に", "へ"),
    "RECIPIENT": ("に",),
    "STATIC": ("に", "で"),
    "ADJUNCT": ("で", "から", "まで", "と"),
    "GEN": ("の",),
}
DEMONSTRATIVES = ("この", "その", "あの", "どの", "こんな", "そんな", "あんな")
DEGREE = ("とても", "かなり", "少し", "すごく", "もっと", "ずっと", "大変")
ADVERBS = (
    *DEGREE,
    "すぐ",
    "よく",
    "ゆっくり",
    "しばらく",
    "いつも",
    "まだ",
    "もう",
    "今朝",
    "昨日",
    "明日",
    "夜に",
    "朝に",
    "昼に",
    "夕方に",
    "毎日",
    "一緒に",
    "完全に",
    "スキーに",
)
PRONOUNS = (
    "私",
    "僕",
    "わたし",
    "ぼく",
    "これ",
    "それ",
    "あれ",
    "ここ",
    "そこ",
    "あそこ",
    "誰",
    "何",
    "どこ",
    "ともだち",
    "子ども",
    "こども",
)
NOMINAL = re.compile(r"[一-龯ァ-ヿー]+(?:さん|ちゃん|くん|たち|ども|方々)?")
ROUTE = re.compile(r"(?:道|坂|山|公園|門|橋|川|空|通り|入口|廊下|廻り|庭|前|辺|街中|バス|電車)$")
LOCATION = re.compile(r"(?:部屋|庭|窓辺|家|学校|教室|駅|店|図書館|公園|地|の上|の中|町|村)$")
QUESTION_PARTICLES = ("か", "の", "かい", "かな")
UTTERANCE_PARTICLES = (*QUESTION_PARTICLES, "よ", "ね", "よね")
ICHIDAN = r"(?:る|た|ない|なかった|ます|ました|ている|ていた|られる|られた)"
VOICE = r"(?:る|た|ない|なかった|ます|ました|ている|ていた)"
VERB_FORMS = {
    "TRANSFER": (
        r"(?:渡|返)(?:す|した|してい[るた]|さない|します|しました)",
        r"送(?:る|った|ってい[るた]|らない|ります|りました)",
    ),
    "STATIVE": (
        rf"(?:い|居|見え|聞こえ){ICHIDAN}",
        r"止ま(?:る|った|ってい[るた]|らない|ります|りました)",
        r"ある|あった|ない|なかった|あります|ありました|ありません",
    ),
    "TRANS": (
        rf"(?:食べ|閉め|開け|見|調べ|教え|渡させ|迎え|止め|起こさせ){ICHIDAN}",
        r"(?:読|飲)む|(?:読|飲)ん(?:だ|でい[るた])|(?:読|飲)まな(?:い|かった)|(?:読|飲)みま(?:す|した)",
        r"(?:書|置|聞|引|焼)(?:く|いた|いてい[るた]|かない|きます|きました)",
        r"(?:買|拾|洗|使)(?:う|った|ってい[るた]|わない|います|いました)",
        r"(?:運|選)(?:ぶ|んだ|ばない|びます|びました)",
        r"(?:切|取|撮|叱|作|塗)(?:る|った|ってい[るた]|らない|ります|りました)",
        r"(?:閉|開)じ(?:る|た|ない|ます|ました)",
    ),
    "STATE": (
        rf"(?:寝|起き|消え|壊れ){ICHIDAN}",
        r"(?:眠|座|立ち止ま)(?:る|った|ってい[るた]|らない|ります|りました)",
        r"咲(?:く|いた|いてい[るた]|かない|きます|きました)",
        r"閉ま(?:る|った|ってい[るた]|らない|ります|りました)",
    ),
    "MOTION": (
        r"歩(?:く|いた|いてい[るた]|かない|きます|きました)",
        r"(?:走|通|渡|入|帰|降)(?:る|った|ってい[るた]|らない|ります|りました)",
        r"泳(?:ぐ|いだ|いでい[るた]|がない|ぎます|ぎました)",
        r"行(?:く|った|ってい[るた]|かない|きます|きました)",
        r"来(?:る|た|ない|ます|ました|ている|ていた)",
    ),
    "PASSIVE": (
        rf"(?:読まれ|書かれ|運ばれ|叱られ|買われ|閉められ|開けられ|見られ|食べられ|渡され){VOICE}",
    ),
}
FINITE = {kind: re.compile(rf"(?:{'|'.join(forms)})$") for kind, forms in VERB_FORMS.items()}
I_FORMS = tuple(sorted((stem + "い" for stem in I_PROPERTIES), key=lambda word: (-len(word), word)))
NA_FORMS = tuple(
    sorted((stem + "な" for stem in NA_PROPERTIES), key=lambda word: (-len(word), word))
)
I_PREDICATE = re.compile(
    r"(?:" + "|".join(re.escape(word.removesuffix("い")) for word in I_FORMS) + r")"
    r"(?:い|かった|くない|くなかった)(?:です)?$"
)
NA_PREDICATE = re.compile(
    r"(?:" + "|".join(re.escape(word.removesuffix("な")) for word in NA_FORMS) + r")"
    r"(?:だ|だった|です|でした)$"
)
COMPLEX_CLAUSE = re.compile(r"[、。！？「」]|ので|のに|けれど|けど|から(?=[一-龯])|こと[がはを]")


def add_spine(
    rules: dict[str, list[Rule]],
    projection: Projection,
    head: str,
    roles: tuple[str, ...],
    specifiers: tuple[Rule, ...],
    adjuncts: tuple[Rule, ...],
) -> None:
    names = {roles: projection.bar}
    for size in range(len(roles)):
        for subset in combinations(roles, size):
            names[subset] = f"{projection.bar}_AVAILABLE_{'_'.join(subset) or 'NONE'}"
    for available, bar in names.items():
        level = Projection(bar, projection.phrase, Side.BEFORE)
        rules[bar].append(level.complement(head))
        rules[bar].extend(level.adjunct(*adjunct) for adjunct in adjuncts)
        for role in available:
            remaining = tuple(slot for slot in available if slot != role)
            rules[bar].append(level.complement(names[remaining], role))
    rules[projection.phrase].extend(projection.specifier(*specifier) for specifier in specifiers)


@cache
def rules_for(kind: str) -> dict[str, list[Rule]]:
    rules = projection_rules()
    add_projection(
        rules,
        Projection("J_N_BAR", "J_NP", Side.BEFORE),
        heads=(("@J_N", ()),),
        specifiers=((), ("@J_DET",)),
        before=(("J_AP_ATTR",), ("J_KP_GEN",)),
    )
    add_projection(
        rules,
        Projection("J_N_BAR_PATH", "J_NP_PATH", Side.BEFORE),
        heads=(("@J_N_PATH", ()),),
        specifiers=((), ("@J_DET",)),
        before=(("J_AP_ATTR",), ("J_KP_GEN",)),
    )
    add_projection(
        rules,
        Projection("J_N_BAR_LOC", "J_NP_LOC", Side.BEFORE),
        heads=(("@J_N_LOC", ()),),
        specifiers=((), ("@J_DET",)),
        before=(("J_AP_ATTR",), ("J_KP_GEN",)),
    )
    add_projection(
        rules,
        Projection("J_A_BAR_ATTR", "J_AP_ATTR", Side.BEFORE),
        heads=(("@J_A_ATTR", ()),),
        specifiers=((), ("@J_DEGREE",)),
    )
    for case in CASE_MARKERS:
        head = f"@J_K_{case}"
        complement = {"PATH": "J_NP_PATH", "STATIC": "J_NP_LOC"}.get(case, "J_NP")
        add_projection(
            rules,
            Projection(f"J_K_BAR_{case}", f"J_KP_{case}", Side.BEFORE),
            heads=((head, (complement,)),),
        )

    object_role = {
        "TRANS": "J_KP_OBJ",
        "TRANSFER": "J_KP_OBJ",
        "MOTION": "J_KP_PATH",
        "PASSIVE": "J_KP_OBJ",
    }.get(kind)
    roles = ("J_KP_GOAL",) + ((object_role,) if object_role else ())
    if kind == "PROPERTY":
        roles = ("J_KP_STATIC",)
    elif kind == "TRANSFER":
        roles += ("J_KP_RECIPIENT",)
    selectors = ((), ("J_KP_NOM",), ("J_KP_TOPIC",), ("J_KP_TOPIC", "J_KP_NOM"))
    if kind == "PROPERTY":
        selectors = (
            *selectors,
            ("@J_DEGREE",),
            ("J_KP_NOM", "@J_DEGREE"),
            ("J_KP_TOPIC", "@J_DEGREE"),
        )
    category = "A" if kind == "PROPERTY" else "V"
    head = "@J_A_FIN" if kind == "PROPERTY" else "@J_V_FIN"
    projection = Projection(f"J_{category}_BAR", f"J_{category}P", Side.BEFORE)
    adjuncts = (("J_KP_ADJUNCT",), ("J_KP_FOCUS",), ("@J_ADV",))
    add_spine(rules, projection, head, roles, selectors, adjuncts)
    for role in roles:
        remainder = tuple(slot for slot in roles if slot != role)
        scrambled = Projection(f"J_V_BAR_AFTER_{role}", f"J_VP_AFTER_{role}", Side.BEFORE)
        add_spine(rules, scrambled, head, remainder, (("J_KP_NOM",), ("J_KP_TOPIC",)), adjuncts)
        rules[projection.phrase].append((role, scrambled.phrase))
    rules[projection.phrase].extend((*adjunct, projection.phrase) for adjunct in adjuncts)
    outer = ("J_KP_TOPIC", "J_KP_NOM") if kind in {"PROPERTY", "STATIVE"} else ("J_KP_TOPIC",)
    rules[projection.phrase].extend((specifier, projection.phrase) for specifier in outer)
    rules["J_CLAUSE"].append((projection.phrase,))
    rules["J_LOOSE"].append((head,))
    rules["J_LOOSE"].extend((f"J_KP_{case}", "J_LOOSE") for case in CASE_MARKERS if case != "GEN")
    rules["J_LOOSE"].append(("@J_ADV", "J_LOOSE"))
    return dict(rules)


def clause_input(sentence: str) -> tuple[str, str, dict[str, set[str]]] | None:
    text = japanese_clause_text(sentence)
    if len(text) > 55 or COMPLEX_CLAUSE.search(text):
        return None
    candidates = (text, *(text.removesuffix(p) for p in UTTERANCE_PARTICLES if text.endswith(p)))
    for clause in candidates:
        heads = [
            (kind, match) for kind, pattern in FINITE.items() if (match := pattern.search(clause))
        ]
        heads.extend(
            ("PROPERTY", match)
            for pattern in (I_PREDICATE, NA_PREDICATE)
            if (match := pattern.search(clause))
        )
        if not heads:
            continue
        kind, head = min(heads, key=lambda pair: pair[1].start())
        prefix = clause[: head.start()]
        words = {match[0] for match in NOMINAL.finditer(prefix)} | set(PRONOUNS)
        lexicon = defaultdict(
            set,
            {
                "J_N": words,
                "J_N_PATH": {word for word in words if ROUTE.search(word)},
                "J_N_LOC": {word for word in words if LOCATION.search(word)},
                "J_DET": set(DEMONSTRATIVES),
                "J_A_ATTR": {word for word in (*I_FORMS, *NA_FORMS) if word in prefix},
                "J_DEGREE": set(DEGREE),
                "J_ADV": set(ADVERBS),
                "J_A_FIN" if kind == "PROPERTY" else "J_V_FIN": {head[0]},
            },
        )
        lexicon.update({f"J_K_{case}": set(markers) for case, markers in CASE_MARKERS.items()})
        return clause, kind, dict(lexicon)
    return None


def projected_japanese(sentence: str) -> bool | None:
    if (chart := clause_input(sentence)) is None:
        return None
    text, kind, lexicon = chart
    rules = rules_for(kind)
    if not recognize(text, rules, lexicon, "J_LOOSE"):
        return None
    return recognize(text, rules, lexicon, "J_CLAUSE")


def japanese_derivation(sentence: str) -> Derivation | None:
    if (chart := clause_input(sentence)) is None:
        return None
    text, kind, lexicon = chart
    return derive(text, rules_for(kind), lexicon, "J_CLAUSE")
