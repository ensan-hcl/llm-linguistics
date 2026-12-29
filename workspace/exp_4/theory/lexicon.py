from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from . import morphology as base


@dataclass(frozen=True)
class Verb:
    lemma: str
    kind: str
    frame: str


NOUNS = tuple(
    dict.fromkeys(
        [
            *base.NOUNS,
            *[
                "新幹線",
                "前",
                "切符",
                "会議",
                "あと",
                "後",
                "同僚",
                "昼食",
                "説明",
                "台所",
                "野菜",
                "新聞",
                "夕食",
                "朝食",
                "朝ご飯",
                "夜ご飯",
                "服",
                "車",
                "バス",
                "自転車",
                "鳥",
                "木",
                "木の葉",
                "森",
                "川",
                "橋",
                "海岸",
                "道路",
                "交差点",
                "建物",
                "駅員",
                "店員",
                "資料",
                "机",
                "電話番号",
                "携帯",
                "財布",
                "鞄",
                "かばん",
                "パソコン",
                "地図",
                "カメラ",
                "手袋",
                "眼鏡",
                "鞄",
                "名前",
                "子供",
                "男",
                "女",
                "男性",
                "女性",
                "家族",
                "両親",
                "祖父",
                "祖母",
                "赤ちゃん",
                "生徒",
                "大学",
                "病院",
                "図書館",
                "机",
                "椅子",
                "学生",
                "会社",
                "会話",
                "質問",
                "答え",
                "意味",
                "文",
                "言葉",
                "言語",
                "空気",
                "光",
                "音",
                "天気",
                "気温",
                "風",
                "雲",
                "夕方",
                "午前",
                "今夜",
                "今朝",
                "今年",
                "来月",
                "来週",
                "週末",
                "一日",
                "一時間",
                "分",
                "秒",
                "日本",
                "東京",
                "京都",
                "大阪",
                "国",
                "世界",
                "旅行",
                "予定",
                "約束",
                "目的",
                "理由",
                "結果",
                "方法",
                "紙",
                "文字",
                "音楽",
                "歌",
                "絵",
                "映像",
                "食べ物",
                "果物",
                "林檎",
                "りんご",
                "米",
                "ご飯",
                "パン",
                "肉",
                "鳥",
                "砂糖",
                "塩",
                "コーヒー",
                "紅茶",
                "お金",
                "友人",
                "記憶",
                "昔",
                "途中",
                "場所",
                "方",
                "人々",
                "方言",
                "机",
                "近所",
                "部屋",
                "窓口",
                "荷物",
                "会員",
                "誰か",
                "何か",
                "どこか",
                "そこ",
                "あそこ",
            ],
        ]
    )
)
TEMPORAL_NOUNS = {"N_BEFORE": {"前"}, "N_AFTER": {"後", "あと"}}
TIME_NOUNS = {
    "今日",
    "昨日",
    "明日",
    "今",
    "今朝",
    "今夜",
    "朝",
    "昼",
    "夜",
    "午前",
    "午後",
    "夕方",
    "来年",
    "今年",
    "来月",
    "来週",
    "週末",
    "春",
    "何時",
    "時間",
    "一日",
    "一時間",
    "分",
    "秒",
    "昔",
}
EVENT_NOUNS = {
    "会議",
    "仕事",
    "旅行",
    "説明",
    "会話",
    "質問",
    "話",
    "約束",
    "休み",
    "昼食",
    "夕食",
    "朝食",
    "朝ご飯",
    "夜ご飯",
}
VEHICLE_NOUNS = {"電車", "新幹線", "車", "バス", "自転車"}
PLACE_NOUNS = VEHICLE_NOUNS | {
    "駅",
    "庭",
    "道",
    "山",
    "坂",
    "海",
    "空",
    "外",
    "上",
    "下",
    "近く",
    "店",
    "家",
    "学校",
    "公園",
    "海外",
    "教室",
    "町",
    "台所",
    "森",
    "川",
    "橋",
    "海岸",
    "道路",
    "交差点",
    "建物",
    "大学",
    "病院",
    "図書館",
    "会社",
    "日本",
    "東京",
    "京都",
    "大阪",
    "国",
    "世界",
    "場所",
    "途中",
    "近所",
    "部屋",
    "窓口",
    "ここ",
    "そこ",
    "あそこ",
    "どこか",
}
HUMAN_NOUNS = {
    "子ども",
    "子供",
    "妹",
    "兄",
    "弟",
    "母",
    "父",
    "医者",
    "友達",
    "友人",
    "客",
    "先生",
    "彼女",
    "彼",
    "作家",
    "私",
    "田中さん",
    "人",
    "人々",
    "同僚",
    "駅員",
    "店員",
    "男",
    "女",
    "男性",
    "女性",
    "家族",
    "両親",
    "祖父",
    "祖母",
    "赤ちゃん",
    "生徒",
    "学生",
    "会員",
    "誰か",
    "方",
}
RECIPIENT_NOUNS = HUMAN_NOUNS | {
    "犬",
    "猫",
    "鳥",
    "魚",
    "会社",
    "店",
    "学校",
    "大学",
    "病院",
    "図書館",
}
ORDINARY_NOUNS = set(NOUNS) - set().union(*TEMPORAL_NOUNS.values())
NOUN_CLASSES = {
    "N_PLACE": PLACE_NOUNS,
    "N_PATH": PLACE_NOUNS | {"窓"},
    "N_SURFACE": ORDINARY_NOUNS & {"窓", "紙", "机", "壁", "黒板", "地図", "ノート"},
    "N_INSTRUMENT": ORDINARY_NOUNS & {"ペン", "鉛筆", "筆", "カメラ", "道具", "テープ", "はさみ"},
    "N_BOOK": ORDINARY_NOUNS & {"本", "雑誌", "ノート", "辞書", "教科書"},
    "N_MOBILE": (ORDINARY_NOUNS - PLACE_NOUNS) | VEHICLE_NOUNS,
    "N_TIME": TIME_NOUNS,
    "N_EVENT": EVENT_NOUNS,
    "N_VEHICLE": VEHICLE_NOUNS,
    "N_HUMAN": HUMAN_NOUNS,
    "N_RECIPIENT": RECIPIENT_NOUNS,
    "N_OTHER": ORDINARY_NOUNS - PLACE_NOUNS,
    **TEMPORAL_NOUNS,
}
I_ADJECTIVES = tuple(
    dict.fromkeys(
        [
            *base.I_ADJECTIVES,
            *[
                "高い",
                "低い",
                "長い",
                "短い",
                "広い",
                "深い",
                "浅い",
                "白い",
                "黒い",
                "黄色い",
                "強い",
                "弱い",
                "重い",
                "軽い",
                "明るい",
                "涼しい",
                "楽しい",
                "悲しい",
                "嬉しい",
                "面白い",
                "速い",
                "遅い",
                "多い",
                "少ない",
                "良い",
                "悪い",
                "いい",
                "怖い",
                "甘い",
                "辛い",
                "痛い",
                "ほしい",
                "若い",
                "丸い",
                "温かい",
                "冷たい",
                "正しい",
                "珍しい",
                "細い",
                "太い",
            ],
        ]
    )
)
STATIVE_I_ADJECTIVES = ("ほしい",)
NA_ADJECTIVES = tuple(
    dict.fromkeys(
        [
            *base.NA_ADJECTIVES,
            *[
                "便利",
                "不便",
                "簡単",
                "複雑",
                "親切",
                "丁寧",
                "大変",
                "大切",
                "安全",
                "危険",
                "不思議",
                "自由",
                "必要",
                "特別",
                "十分",
                "上手",
                "下手",
                "嫌い",
                "素敵",
                "幸せ",
                "健康",
                "暇",
            ],
        ]
    )
)
STATIVE_NA_ADJECTIVES = tuple(
    lemma for lemma in NA_ADJECTIVES if lemma in {"好き", "嫌い", "得意", "苦手", "上手", "下手"}
)
DETERMINERS = tuple(dict.fromkeys([*base.DET, "どの", "こんな", "そんな", "あんな", "各"]))
ADVERBS = tuple(
    dict.fromkeys(
        [
            *(word for word in base.ADVERBS if word != "なかなか"),
            *[
                "とても",
                "すぐ",
                "ゆっくり",
                "しばらく",
                "たぶん",
                "もっと",
                "ずっと",
                "いつも",
                "よく",
                "たまに",
                "時々",
                "すでに",
                "ぜひ",
                "きっと",
                "少し",
                "たくさん",
                "かなり",
                "あまり",
                "ほぼ",
                "まず",
                "次に",
                "それから",
                "ここ",
                "そこ",
                "あそこ",
                "まっすぐ",
                "本当に",
                "どう",
                "いつ",
                "なぜ",
                "もちろん",
                "ちょうど",
                "もうすぐ",
                "昨夜",
                "今朝",
                "一度",
                "一言",
            ],
        ]
    )
)
NEGATIVE_ADVERBS = tuple(
    dict.fromkeys([*base.NEGATIVE_ADVERBS, "めったに", "ろくに", "少しも", "なかなか"])
)
INDEXED_NPIS = ("何も", "誰も", "誰にも", "どこにも")
FREE_NPIS = tuple(word for word in NEGATIVE_ADVERBS if word not in INDEXED_NPIS)
SCALAR_ADVERBS = ("なかなか",)
WH = ("誰", "どこ", "何", "いつ")
NUMBERS = (*base.NUMBERS, "百", "千", "万", "何")
COUNTERS = (
    *base.COUNTERS,
    "匹",
    "羽",
    "回",
    "日",
    "分",
    "秒",
    "年",
    "月",
    "歳",
    "人前",
)
HUMAN_COUNTERS = {"人"}
BOOK_COUNTERS = {"冊"}
PATH_VERBS = {
    "歩く",
    "行く",
    "走る",
    "出る",
    "泳ぐ",
    "帰る",
    "出発する",
    "渡る",
    "登る",
    "飛ぶ",
    "降りる",
}
RECIPIENT_TRANSFER_VERBS = {"渡す", "貸す", "返す", "見せる"}
SPECIAL_FRAMES = {
    "P": PATH_VERBS,
    "G": {"着く", "到着する"},
    "M": {"来る", "入る", "乗る", "来日する", "戻る", "返る"},
    "W": {"通る", "散歩する"},
    "E": {"ある", "いる"},
    "R": {"結婚する"},
    "C": {"分かる"},
    "L": {"見える", "聞こえる"},
    "Q": {
        "言う",
        "思う",
        "聞く",
        "話す",
        "書く",
        "考える",
        "決める",
        "答える",
        "確かめる",
        "確認する",
        "知る",
        "見る",
        "質問する",
    },
    "QH": {"教える", "伝える", "説明する"},
    "X": RECIPIENT_TRANSFER_VERBS | {"送る", "届ける", "運ぶ"},
    "K": {"勉強する", "学ぶ", "研究する"},
}
FRAME_DESCRIPTIONS = {
    "I": "intransitive",
    "T": "transitive",
    "P": "path motion",
    "G": "arrival",
    "M": "directional motion",
    "W": "traversal and nondirectional motion",
    "E": "existential",
    "R": "reciprocal",
    "C": "cognitive stative",
    "L": "perception and resemblance",
    "Q": "transitive quotation-taking",
    "QH": "recipient transfer with quotation-taking",
    "X": "physical transfer",
    "K": "content-transitive activity",
    "S": "derived stative",
}

EXTRA_VERBS = {
    ("godan", "I"): (
        "分かる 飛ぶ 通る 渡る 登る 笑う 泣く 鳴く 動く 死ぬ 立つ 座る 曲がる 集まる "
        "続く 進む 勝つ 困る 残る 戻る 返る 変わる 治る 減る 太る 光る 暮らす "
        "遊ぶ 違う 開く 起こる"
    ),
    ("godan", "T"): (
        "切る 置く 売る 打つ 引く 押す 払う 直す 返す 貸す 消す 結ぶ 運ぶ "
        "拾う 叩く 洗う 磨く 歌う 習う 誘う 選ぶ 持つ 測る 触る 呼ぶ 望む 残す 出す 冷ます"
    ),
    ("ichidan", "I"): (
        "吠える 消える 落ちる 増える 痩せる 冷える 降りる 見える 聞こえる "
        "疲れる 生まれる 過ぎる 覚める 泣ける 負ける"
    ),
    ("ichidan", "T"): (
        "閉める 閉じる 捨てる 助ける 覚える 見せる 受ける 伝える 比べる 調べる 始める "
        "止める 考える 入れる 変える 届ける 集める 温める 忘れる"
    ),
    ("suru", "I"): "散歩する 旅行する 到着する 出発する 結婚する 勉強する",
    ("suru", "T"): (
        "説明する 確認する 掃除する 質問する 調査する 料理する 研究する 準備する 修理する"
    ),
}
AUXILIARIES = {
    "いる": "ichidan",
    "しまう": "godan",
    "おく": "godan",
    "みる": "ichidan",
    "もらう": "godan",
    "あげる": "ichidan",
    "くれる": "ichidan",
    "いく": "godan",
    "くる": "kuru",
}
COMPOUNDS = {
    "続ける": "ichidan",
    "続く": "godan",
    "始める": "ichidan",
    "終える": "ichidan",
    "終わる": "godan",
    "直す": "godan",
    "過ぎる": "ichidan",
}
STEM_ADJECTIVES = ("やすい", "にくい")
RESULTATIVE = "ある"
OBLIGATION_PREDICATES = {"いける": "ichidan", "なる": "godan"}
PARTICLES = (
    "が",
    "は",
    "に",
    "で",
    "へ",
    "と",
    "から",
    "まで",
    "も",
    "には",
    "では",
    "からは",
    "へは",
    "までは",
    "とは",
    "にも",
    "へも",
    "でも",
    "までも",
    "にだけ",
    "だけに",
    "までに",
    "からも",
    "までの",
    "より",
    "よりも",
)


def verbs() -> list[Verb]:
    source = {lemma: key for key, lemmas in base.VERBS.items() for lemma in lemmas}
    source.update({lemma: key for key, lemmas in EXTRA_VERBS.items() for lemma in lemmas.split()})
    frames = {lemma: frame for frame, lemmas in SPECIAL_FRAMES.items() for lemma in lemmas}
    return [
        Verb(lemma, kind, frames.get(lemma, frame))
        for lemma, (kind, frame) in sorted(source.items())
    ]


def inflect(lemma: str, kind: str) -> base.Inflection:
    if lemma == "いく":
        forms = base.inflect("行く", kind)
        from dataclasses import replace

        return replace(
            forms,
            plain="いく",
            stem="いき",
            negative="いかない",
            conditional="いけば",
            volitional="いこう",
            te="いって",
            past="いった",
            passive="いかれる",
            potential="いける",
            causative="いかせる",
        )
    if lemma == "くる":
        return base.Inflection(
            "くる",
            "き",
            "こない",
            "くれば",
            "こよう",
            "きて",
            "きた",
            "こられる",
            "こられる",
            "こさせる",
        )
    return base.inflect(lemma, kind)


def verb_forms(forms: base.Inflection) -> dict[str, set[str]]:
    result = base.verb_forms(forms)
    result["adnom_pos"] = {forms.plain, forms.past}
    result["adnom_neg"] = result["plain_neg"].copy()
    result["indicative_pos"] = result["adnom_pos"].copy()
    result["indicative_neg"] = result["adnom_neg"].copy()
    result["volitional_pos"] = {forms.volitional}
    result["nonpast_pos"] = {forms.plain}
    result["nonpast_neg"] = {forms.negative}
    result["past_pos"] = {forms.past}
    result["past_neg"] = {forms.negative[:-1] + "かった"}
    result["directive_neg"] = {forms.plain + "な"}
    result["naide_neg"] = {forms.negative + "で"}
    if forms.plain == "来る":
        imperative = {"来い"}
    elif forms.plain == "くる":
        imperative = {"こい"}
    elif forms.plain == "くれる":
        imperative = {"くれ"}
    elif forms.plain.endswith("する") and forms.stem == forms.plain[:-2] + "し":
        imperative = {forms.stem + "ろ", forms.plain[:-2] + "せよ"}
    elif forms.plain == forms.stem + "る":
        imperative = {forms.stem + "ろ", forms.stem + "よ"}
    else:
        imperative = {forms.conditional[:-1]}
    result["directive_pos"] = imperative
    return result


def adjective_forms(lemma: str) -> dict[str, set[str]]:
    inflection_base = "よい" if lemma == "いい" else lemma
    result = base.adjective_forms(inflection_base)
    focused = inflection_base[:-1] + "くは"
    result["plain_neg"].update((focused + "ない", focused + "なかった"))
    result["polite_neg"].update(
        focused + suffix
        for suffix in ("ないです", "なかったです", "ありません", "ありませんでした")
    )
    result["te_neg"].add(focused + "なくて")
    result["cond_neg"].update((focused + "なければ", focused + "なかったら"))
    result["nonpast_pos"] = {inflection_base}
    result["nonpast_neg"] = {inflection_base[:-1] + "くない", focused + "ない"}
    result["past_pos"] = {inflection_base[:-1] + "かった"}
    result["past_neg"] = {inflection_base[:-1] + "くなかった", focused + "なかった"}
    if lemma == "いい":
        result["plain_pos"].add("いい")
        result["nonpast_pos"].add("いい")
    result["adnom_pos"] = result["plain_pos"].copy()
    result["adnom_neg"] = result["plain_neg"].copy()
    result["indicative_pos"] = result["plain_pos"].copy()
    result["indicative_neg"] = result["plain_neg"].copy()
    return result


DesireProjection = Literal["forms", "stem", "none"]


def verb_projections(
    frame: str, forms: base.Inflection, *, desire: DesireProjection = "forms"
) -> list[tuple[str, dict[str, set[str]]]]:
    transitive = {"T", "H", "Q", "QH", "X", "K"}
    projections = [(frame, forms)]
    if forms.plain != RESULTATIVE:
        passive = inflect(forms.passive, "ichidan")
        causative = inflect(forms.causative, "ichidan")
        potential = inflect(forms.potential, "ichidan")
        potential_frame = "S" if frame in transitive else frame
        projections.extend(
            (
                ("I", passive),
                (potential_frame, potential),
                ("T", causative),
                (frame, inflect(causative.passive, "ichidan")),
            )
        )
        # Indirect passives can retain an object.
        if frame in transitive or frame in {"P", "W", "D"}:
            projections.append((frame, passive))
        if frame in {"Q", "QH"}:
            projections.extend(((frame, potential), (frame, causative)))

    entries = []
    for role, conjugation in dict.fromkeys(projections):
        entries.append((f"V{role}", verb_forms(conjugation)))
        stative = "S" if role in transitive else role
        if desire == "forms":
            entries.append((f"V{stative}", adjective_forms(conjugation.stem + "たい")))
        elif desire == "stem":
            entries.append((f"DESIRE_{stative}", {"stem_pos": {conjugation.stem}}))
    return entries


def build_lexicon(verb_inventory: Iterable[Verb]) -> dict[str, set[str]]:
    lex: dict[str, set[str]] = defaultdict(set)
    for key, values in {
        "N": ORDINARY_NOUNS,
        **NOUN_CLASSES,
        "DET": DETERMINERS,
        "ADV": ADVERBS,
        "NEG_ADV": NEGATIVE_ADVERBS,
        "NPI_FREE": FREE_NPIS,
        "NPI_INDEX": INDEXED_NPIS,
        "SCALE_ADV": SCALAR_ADVERBS,
        "NA": tuple(lemma for lemma in NA_ADJECTIVES if lemma not in STATIVE_NA_ADJECTIVES),
        "NA_STAT": STATIVE_NA_ADJECTIVES,
        "WH": WH,
        "NUM": NUMBERS,
        "COUNTER": tuple(
            counter for counter in COUNTERS if counter not in HUMAN_COUNTERS | BOOK_COUNTERS
        ),
        "COUNTER_HUMAN": HUMAN_COUNTERS,
        "COUNTER_BOOK": BOOK_COUNTERS,
        "COP_plain_pos": ("だ", "だった", "である"),
        "COP_nonpast_pos": ("だ", "である"),
        "COP_plain_neg": ("ではない", "ではなかった", "じゃない", "じゃなかった"),
        "COP_indicative_pos": ("だ", "だった", "である"),
        "COP_indicative_neg": ("ではない", "ではなかった", "じゃない", "じゃなかった"),
        "COP_nonpast_neg": ("ではない", "じゃない"),
        "COP_past_pos": ("だった",),
        "COP_past_neg": ("ではなかった", "じゃなかった"),
        "COP_adnom_pos": ("だった", "である"),
        "COP_adnom_neg": ("ではない", "ではなかった", "じゃない", "じゃなかった"),
        "COP_polite_pos": ("です", "でした"),
        "COP_polite_neg": ("ではありません", "ではありませんでした"),
        "COP_te_pos": ("で",),
        "COP_te_neg": ("ではなくて",),
        "COP_cond_pos": ("なら", "だったら"),
        "COP_cond_neg": ("ではなければ", "ではなかったら"),
        "NA_adnom_pos": ("な", "だった", "である"),
        "NA_adnom_neg": ("ではない", "ではなかった", "じゃない", "じゃなかった"),
        "REQUEST": ("ください",),
    }.items():
        lex[key].update(values)

    def update(prefix: str, forms: dict[str, set[str]]) -> None:
        for category, words in forms.items():
            lex[f"{prefix}_{category}"].update(words)

    for entry in verb_inventory:
        forms = inflect(entry.lemma, entry.kind)
        for prefix, entries in verb_projections(entry.frame, forms):
            update(prefix, entries)
        if entry.lemma == RESULTATIVE:
            negative_forms = {
                category: words
                for category, words in verb_forms(forms).items()
                if category.endswith("_neg")
            }
            negative_forms["polite_neg"].update(("ないです", "なかったです"))
            update("EXIST", negative_forms)
            existential = verb_forms(forms)
            existential.update(negative_forms)
            update("EXIST_EVENT", existential)
            update("RESULT", existential)

    for lemma in I_ADJECTIVES:
        update("A_STAT" if lemma in STATIVE_I_ADJECTIVES else "A", adjective_forms(lemma))
        if lemma == "いい":
            lex["ADV"].add("よく")
        else:
            lex["ADV"].add(lemma[:-1] + "く")
            if lemma not in STATIVE_I_ADJECTIVES:
                lex["NA"].add(lemma[:-1] + "そう")
    for lemma, kind in AUXILIARIES.items():
        forms = inflect(lemma, kind)
        prefix = "RECEIVE" if lemma == "もらう" else "AUX"
        update(prefix, verb_forms(forms))
        update(prefix, adjective_forms(forms.stem + "たい"))
        if lemma != "いる":
            update(prefix, verb_forms(inflect(forms.potential, "ichidan")))
        causative = inflect(forms.causative, "ichidan")
        update("AUX_CAUS", verb_forms(causative))
        update("AUX_CAUS_PASS", verb_forms(inflect(causative.passive, "ichidan")))
        if lemma != "いる":
            update("AUX_PASS", verb_forms(inflect(forms.passive, "ichidan")))
    for lemma, kind in OBLIGATION_PREDICATES.items():
        obligation = inflect(lemma, kind)
        for form, words in verb_forms(obligation).items():
            if form.endswith("_neg"):
                category = form.removesuffix("_neg")
                lex[f"OBLIGATION_{category}"].update(words)
    update("WISH", adjective_forms("ほしい"))
    for lemma, kind in COMPOUNDS.items():
        prefix = "COMPOUND_I" if lemma == "続く" else "COMPOUND"
        update(prefix, verb_forms(inflect(lemma, kind)))
    for lemma in STEM_ADJECTIVES:
        update("EASE", adjective_forms(lemma))
    return dict(lex)


def vocabulary() -> dict:
    return {
        "nouns": sorted(NOUNS),
        "noun_classes": {key: sorted(values) for key, values in NOUN_CLASSES.items()},
        "verbs": [
            {"lemma": verb.lemma, "conjugation": verb.kind, "frame": verb.frame} for verb in verbs()
        ],
        "verb_frames": FRAME_DESCRIPTIONS,
        "i_adjectives": sorted(I_ADJECTIVES),
        "stative_i_adjectives": sorted(STATIVE_I_ADJECTIVES),
        "na_adjectives": sorted(NA_ADJECTIVES),
        "stative_na_adjectives": sorted(STATIVE_NA_ADJECTIVES),
        "determiners": sorted(DETERMINERS),
        "adverbs": sorted(ADVERBS),
        "negative_adverbs": sorted(NEGATIVE_ADVERBS),
        "negative_adverb_classes": {
            "NPI_FREE": sorted(FREE_NPIS),
            "NPI_INDEX": sorted(INDEXED_NPIS),
        },
        "scalar_adverbs": sorted(SCALAR_ADVERBS),
        "interrogatives": list(WH),
        "numerals": list(NUMBERS),
        "counters": list(COUNTERS),
        "particles": list(PARTICLES),
        "auxiliaries": list(AUXILIARIES),
        "auxiliary_derivations": ["causative", "passive", "causative-passive"],
        "resultative_auxiliary": RESULTATIVE,
        "obligation_suffixes": sorted(
            inflect(lemma, kind).negative for lemma, kind in OBLIGATION_PREDICATES.items()
        ),
        "event_existential": "ある",
        "compound_verbs": list(COMPOUNDS),
        "stem_adjectives": list(STEM_ADJECTIVES),
    }
