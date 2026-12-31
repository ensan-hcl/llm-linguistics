import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import replace
from functools import cache
from itertools import combinations

from llm_linguistics.chart import Derivation, Rule, derive, recognize

from .japanese import I_PROPERTIES, NA_PROPERTIES
from .movement import JA_OPERATOR, JA_RELATIVE, JA_THEME, Site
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


WH_WORDS = ("誰", "だれ", "何", "なに", "どこ", "どれ")
WH_IN_CLAUSE = re.compile(
    r"(?:誰|だれ|何|なに|どこ|どれ)(?:が|を|に|へ|で|と|から)|どの[一-龯ァ-ヿー]"
)


def add_spine(
    rules: dict[str, list[Rule]],
    projection: Projection,
    head: str,
    roles: tuple[str, ...],
    specifiers: tuple[Rule, ...],
    adjuncts: tuple[Rule, ...],
    required: frozenset[str] = frozenset(),
) -> None:
    names = {roles: projection.bar}
    for size in range(len(roles)):
        for subset in combinations(roles, size):
            names[subset] = f"{projection.bar}_AVAILABLE_{'_'.join(subset) or 'NONE'}"
    for available, bar in names.items():
        level = Projection(bar, projection.phrase, Side.BEFORE)
        if required.isdisjoint(available):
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
    upper = JA_RELATIVE.merge(rules, Site.UPPER, "NOMINAL_HEAD", ("@J_REL_HEAD",))
    for role in ("SUBJECT", "OBJECT"):
        lower = JA_RELATIVE.merge(rules, Site.LOWER, role)
        rules["J_N_BAR"].append((f"@J_REL_BODY_{role}", lower, upper))
    add_japanese_chains(rules, kind, head, roles, selectors, adjuncts)
    return dict(rules)


def add_japanese_chains(
    rules: dict[str, list[Rule]],
    kind: str,
    head: str,
    roles: tuple[str, ...],
    selectors: tuple[Rule, ...],
    adjuncts: tuple[Rule, ...],
) -> None:
    wh_top = JA_OPERATOR.merge(rules, Site.UPPER, "QUESTION")
    add_projection(
        rules,
        Projection("J_WH_N_BAR", "J_WH_NP", Side.BEFORE),
        heads=(("@J_WH_N", ()),),
    )
    rules["J_WH_NP"].append(("@J_WH_DET", "J_N_BAR"))
    for case in ("NOM", "OBJ", "PATH", "GOAL", "ADJUNCT"):
        slot = f"J_KP_{case}"
        if case not in {"NOM", "ADJUNCT"} and slot not in roles:
            continue
        phrase = f"J_WH_KP_{case}"
        add_projection(
            rules,
            Projection(f"J_WH_K_BAR_{case}", phrase, Side.BEFORE),
            heads=((f"@J_K_{case}", ("J_WH_NP",)),),
        )
        lower = JA_OPERATOR.merge(rules, Site.LOWER, case, (phrase,))
        projection = Projection(f"J_WH_BAR_{case}", f"J_WH_XP_{case}", Side.BEFORE)
        if case == "NOM":
            wh_specifiers = ((lower,), ("J_KP_TOPIC", lower))
            if kind in {"PROPERTY", "STATIVE"}:
                wh_specifiers += ((lower, "J_KP_NOM"), ("J_KP_NOM", lower))
            add_spine(rules, projection, head, roles, wh_specifiers, adjuncts)
        else:
            remaining = tuple(role for role in roles if role != slot)
            add_spine(
                rules,
                projection,
                head,
                (*remaining, lower),
                selectors,
                adjuncts,
                frozenset({lower}),
            )
            scrambled = Projection(f"J_WH_BAR_AFTER_{case}", f"J_WH_XP_AFTER_{case}", Side.BEFORE)
            add_spine(rules, scrambled, head, remaining, (("J_KP_NOM",), ("J_KP_TOPIC",)), adjuncts)
            rules[projection.phrase].append((lower, scrambled.phrase))
        rules["J_QUESTION"].append((wh_top, projection.phrase))

    if kind == "PASSIVE":
        upper = JA_THEME.merge(rules, Site.UPPER, "NOM", ("J_KP_NOM",), ("J_KP_TOPIC",))
        lower = JA_THEME.merge(rules, Site.LOWER, "THEME")
        rules["J_PASSIVE_HEAD"].append((lower, head))
        passive = Projection("J_PASSIVE_BAR", "J_PASSIVE_XP", Side.BEFORE)
        direct_roles = tuple(role for role in roles if role != "J_KP_OBJ")
        add_spine(rules, passive, "J_PASSIVE_HEAD", direct_roles, ((upper,), ()), adjuncts)
        retained_object = Projection("J_INDIRECT_PASSIVE_BAR", "J_INDIRECT_PASSIVE_XP", Side.BEFORE)
        add_spine(rules, retained_object, head, roles, selectors, adjuncts, frozenset({"J_KP_OBJ"}))
        rules[passive.phrase].extend((*adjunct, passive.phrase) for adjunct in adjuncts)
        rules["J_CLAUSE"] = [(passive.phrase,), (retained_object.phrase,)]

    if kind in {"TRANS", "TRANSFER", "STATE", "STATIVE", "MOTION"}:
        upper = JA_RELATIVE.occurrence(Site.UPPER, "NOMINAL_HEAD")
        lower_subject = JA_RELATIVE.occurrence(Site.LOWER, "SUBJECT")
        subject_relative = Projection("J_REL_SUBJ_BAR", "J_REL_SUBJ_XP", Side.BEFORE)
        add_spine(rules, subject_relative, head, roles, ((lower_subject,),), adjuncts)
        rules["J_RELATIVE_SUBJECT"].append((subject_relative.phrase, upper))
        if "J_KP_OBJ" in roles:
            lower_object = JA_RELATIVE.occurrence(Site.LOWER, "OBJECT")
            object_relative = Projection("J_REL_OBJ_BAR", "J_REL_OBJ_XP", Side.BEFORE)
            remaining = tuple(lower_object if role == "J_KP_OBJ" else role for role in roles)
            add_spine(
                rules,
                object_relative,
                head,
                remaining,
                selectors,
                adjuncts,
                frozenset({lower_object}),
            )
            rules["J_RELATIVE_OBJECT"].append((object_relative.phrase, upper))


def clause_input(
    sentence: str, *, with_relatives: bool = True
) -> tuple[str, str, dict[str, set[str]]] | None:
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
                "J_WH_N": set(WH_WORDS),
                "J_WH_DET": {"どの"},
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
        if with_relatives:
            for match in NOMINAL.finditer(prefix):
                if match.start() < 3 or prefix[match.start() - 1] not in "たるだい":
                    continue
                for start in range(match.start() - 2):
                    if start and prefix[start - 1] not in "はがをにでも":
                        continue
                    body = prefix[start : match.start()]
                    noun = match[0]
                    for _, role, _ in relative_charts(body, noun):
                        lexicon[f"J_REL_BODY_{role}"].add(body)
                        lexicon["J_REL_HEAD"].add(noun)
        return clause, kind, dict(lexicon)
    return None


def relative_charts(body: str, noun: str) -> Iterator[tuple[str, str, dict[str, set[str]]]]:
    if (candidate := clause_input(body, with_relatives=False)) is None:
        return
    clause, kind, lexicon = candidate
    if clause != body:
        return
    lexicon["J_REL_HEAD"] = {noun}
    rules = rules_for(kind)
    for role in ("SUBJECT", "OBJECT"):
        root = f"J_RELATIVE_{role}"
        if root in rules and recognize(body + noun, rules, lexicon, root):
            yield kind, role, lexicon


def relative_phrase(sentence: str) -> Derivation | None:
    text = japanese_clause_text(sentence)
    if len(text) > 35 or COMPLEX_CLAUSE.search(text):
        return None
    for end in range(3, len(text)):
        noun = text[end:]
        if not NOMINAL.fullmatch(noun):
            continue
        for kind, role, lexicon in relative_charts(text[:end], noun):
            return derive(text, rules_for(kind), lexicon, f"J_RELATIVE_{role}")
    return None


def clause_root(sentence: str, text: str) -> str:
    normalized = japanese_clause_text(sentence)
    if WH_IN_CLAUSE.search(text) and (
        normalized.endswith("か") or sentence.rstrip().endswith(("?", "？"))
    ):
        return "J_QUESTION"
    return "J_CLAUSE"


def projected_japanese(sentence: str) -> bool | None:
    if (chart := clause_input(sentence)) is None:
        return None
    text, kind, lexicon = chart
    rules = rules_for(kind)
    if "J_REL_HEAD" in lexicon:
        if recognize(text, rules, lexicon, clause_root(sentence, text)):
            return True
        lexicon = {name: words for name, words in lexicon.items() if not name.startswith("J_REL_")}
        return False if recognize(text, rules, lexicon, "J_LOOSE") else None
    if not recognize(text, rules, lexicon, "J_LOOSE"):
        return None
    return recognize(text, rules, lexicon, clause_root(sentence, text))


def japanese_derivation(sentence: str) -> Derivation | None:
    if (chart := clause_input(sentence)) is None:
        return relative_phrase(sentence)
    text, kind, lexicon = chart
    tree = derive(text, rules_for(kind), lexicon, clause_root(sentence, text))
    return expand_relative_tree(text, tree) if tree else None


def expand_relative_tree(text: str, tree: Derivation) -> Derivation:
    # Relative clauses are charted separately, with their own predicate and gap.
    if tree.children and tree.children[0].symbol.startswith("@J_REL_BODY_"):
        body, _, head = tree.children
        role = body.symbol.removeprefix("@J_REL_BODY_")
        for kind, other_role, lexicon in relative_charts(
            text[body.start : body.end], text[head.start : head.end]
        ):
            if role != other_role:
                continue
            parsed = derive(
                text[body.start : head.end], rules_for(kind), lexicon, f"J_RELATIVE_{role}"
            )
            if parsed:
                return replace(tree, children=(shift_tree(parsed, body.start),))
    return replace(
        tree, children=tuple(expand_relative_tree(text, child) for child in tree.children)
    )


def shift_tree(tree: Derivation, offset: int) -> Derivation:
    return Derivation(
        tree.symbol,
        tree.start + offset,
        tree.end + offset,
        tuple(shift_tree(child, offset) for child in tree.children),
    )
