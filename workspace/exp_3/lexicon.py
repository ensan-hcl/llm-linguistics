from collections import defaultdict
from dataclasses import dataclass

from workspace.exp_2 import morphology as base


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
            ],
        ]
    )
)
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
DETERMINERS = tuple(dict.fromkeys([*base.DET, "どの", "こんな", "そんな", "あんな", "各"]))
ADVERBS = tuple(
    dict.fromkeys(
        [
            *base.ADVERBS,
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
NEGATIVE_ADVERBS = tuple(dict.fromkeys([*base.NEGATIVE_ADVERBS, "めったに", "ろくに", "少しも"]))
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
PATH_VERBS = {
    "歩く",
    "行く",
    "走る",
    "出る",
    "泳ぐ",
    "帰る",
    "通る",
    "渡る",
    "登る",
    "降りる",
    "飛ぶ",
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
    "直す": "godan",
    "過ぎる": "ichidan",
}
STEM_ADJECTIVES = ("やすい", "にくい", "たい")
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
    "にも",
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
    return [
        Verb(lemma, kind, "P" if lemma in PATH_VERBS else frame)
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
    return result


def adjective_forms(lemma: str) -> dict[str, set[str]]:
    result = base.adjective_forms("よい" if lemma == "いい" else lemma)
    if lemma == "いい":
        result["plain_pos"].add("いい")
    result["adnom_pos"] = result["plain_pos"].copy()
    result["adnom_neg"] = result["plain_neg"].copy()
    return result


def build_lexicon() -> dict[str, set[str]]:
    lex: dict[str, set[str]] = defaultdict(set)
    for key, values in {
        "N": NOUNS,
        "DET": DETERMINERS,
        "ADV": ADVERBS,
        "NEG_ADV": NEGATIVE_ADVERBS,
        "NA": NA_ADJECTIVES,
        "WH": WH,
        "NUM": NUMBERS,
        "COUNTER": COUNTERS,
        "COP_plain_pos": ("だ", "だった", "である"),
        "COP_plain_neg": ("ではない", "ではなかった", "じゃない", "じゃなかった"),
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
    }.items():
        lex[key].update(values)

    def update(prefix: str, forms: dict[str, set[str]]) -> None:
        for category, words in forms.items():
            lex[f"{prefix}_{category}"].update(words)

    for entry in verbs():
        forms = inflect(entry.lemma, entry.kind)
        derived = [(entry.frame, forms)]
        if entry.lemma != "ある":
            # Passive may retain an object in an indirect-passive construction.
            derived += [
                ("I", inflect(forms.passive, "ichidan")),
                (entry.frame, inflect(forms.potential, "ichidan")),
                ("T", inflect(forms.causative, "ichidan")),
            ]
            if entry.frame == "T":
                derived.append(("T", inflect(forms.passive, "ichidan")))
        for frame, conjugation in derived:
            update(f"V{frame}", verb_forms(conjugation))
            update(f"V{frame}", adjective_forms(conjugation.stem + "たい"))

    for lemma in I_ADJECTIVES:
        update("A", adjective_forms(lemma))
        if lemma == "いい":
            lex["ADV"].add("よく")
        else:
            lex["ADV"].add(lemma[:-1] + "く")
            if lemma != "ほしい":
                lex["NA"].add(lemma[:-1] + "そう")
    lex["A_plain_neg"].update(("ない", "なかった"))
    lex["A_adnom_neg"].update(("ない", "なかった"))
    lex["A_polite_neg"].update(("ないです", "ありません", "ありませんでした"))
    for lemma, kind in AUXILIARIES.items():
        forms = inflect(lemma, kind)
        update("AUX", verb_forms(forms))
        update("AUX", adjective_forms(forms.stem + "たい"))
        if lemma != "いる":
            update("AUX", verb_forms(inflect(forms.potential, "ichidan")))
    update("AUX", adjective_forms("ほしい"))
    lex["AUX_polite_pos"].add("ください")
    for lemma, kind in COMPOUNDS.items():
        update("COMPOUND", verb_forms(inflect(lemma, kind)))
    for lemma in STEM_ADJECTIVES:
        update("COMPOUND", adjective_forms(lemma))
    return dict(lex)


def vocabulary() -> dict:
    return {
        "nouns": sorted(NOUNS),
        "verbs": [
            {"lemma": verb.lemma, "conjugation": verb.kind, "frame": verb.frame} for verb in verbs()
        ],
        "i_adjectives": sorted(I_ADJECTIVES),
        "na_adjectives": sorted(NA_ADJECTIVES),
        "determiners": sorted(DETERMINERS),
        "adverbs": sorted(ADVERBS),
        "negative_adverbs": sorted(NEGATIVE_ADVERBS),
        "interrogatives": list(WH),
        "numerals": list(NUMBERS),
        "counters": list(COUNTERS),
        "particles": list(PARTICLES),
        "auxiliaries": list(AUXILIARIES),
        "compound_verbs": list(COMPOUNDS),
        "stem_adjectives": list(STEM_ADJECTIVES),
    }
