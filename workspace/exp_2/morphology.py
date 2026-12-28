from collections import defaultdict
from dataclasses import dataclass

# Open-class lexical inventory for this controlled domain. No sentence labels or
# corpus strings are consulted by the recognizer.
NOUNS = [
    "雨",
    "子ども",
    "電車",
    "駅",
    "花",
    "庭",
    "財布",
    "道",
    "妹",
    "医者",
    "空",
    "犬",
    "猫",
    "山",
    "雪",
    "窓",
    "母",
    "手紙",
    "弟",
    "牛乳",
    "友達",
    "電話",
    "客",
    "箱",
    "先生",
    "今日",
    "部屋",
    "仕事",
    "料理",
    "坂",
    "彼女",
    "靴",
    "兄",
    "作家",
    "海",
    "問題",
    "本",
    "机",
    "上",
    "鍵",
    "私",
    "時計",
    "友人",
    "店",
    "家",
    "椅子",
    "学校",
    "近く",
    "公園",
    "こと",
    "魚",
    "荷物",
    "写真",
    "父",
    "宿題",
    "漢字",
    "時間",
    "映画",
    "外",
    "お茶",
    "春",
    "桜",
    "別",
    "彼",
    "日本語",
    "メモ",
    "田中さん",
    "昼",
    "会社",
    "ここ",
    "人",
    "下",
    "海外",
    "学生",
    "教室",
    "水",
    "傘",
    "もの",
    "布団",
    "夜",
    "町",
    "話",
    "朝",
    "午後",
    "昨日",
    "明日",
    "来年",
    "今",
    "何時",
    "休み",
    "ため",
]
I_ADJECTIVES = [
    "暑い",
    "おいしい",
    "遠い",
    "新しい",
    "青い",
    "難しい",
    "近い",
    "古い",
    "赤い",
    "狭い",
    "暗い",
    "早い",
    "寒い",
    "眠い",
    "安い",
    "忙しい",
    "大きい",
    "小さい",
]
NA_ADJECTIVES = ["静か", "急", "元気", "有名", "丈夫", "好き", "きれい"]

VERBS = {
    # I: cannot license accusative; T: can license accusative, including path を.
    ("godan", "I"): [
        "降る",
        "眠る",
        "止まる",
        "咲く",
        "見つかる",
        "積もる",
        "急ぐ",
        "会う",
        "閉まる",
        "終わる",
        "遊ぶ",
        "着く",
        "帰る",
        "休む",
        "住む",
        "泳ぐ",
        "決まる",
        "驚く",
        "乗る",
        "なる",
        "ある",
        "開く",
        "始まる",
        "入る",
    ],
    ("godan", "T"): [
        "書く",
        "飲む",
        "運ぶ",
        "買う",
        "読む",
        "探す",
        "作る",
        "選ぶ",
        "焼く",
        "送る",
        "撮る",
        "歩く",
        "行く",
        "走る",
        "聞く",
        "思う",
        "言う",
        "取る",
        "学ぶ",
        "渡す",
        "使う",
        "話す",
        "持つ",
        "知る",
        "待つ",
    ],
    ("ichidan", "I"): ["起きる", "遅れる", "壊れる", "寝る", "出る", "いる"],
    (
        "ichidan",
        "T",
    ): [
        "開ける",
        "食べる",
        "終える",
        "見る",
        "続ける",
        "決める",
        "確かめる",
        "忘れる",
        "教える",
        "諦める",
        "答える",
        "借りる",
        "片付ける",
    ],
    ("suru", "T"): ["する"],
    ("suru", "I"): ["電話する", "留学する", "来日する"],
    ("kuru", "I"): ["来る"],
}
# 走る licenses path を, while the causative derivation also licenses an object.

DET = ["この", "その", "あの", "大きな", "小さな"]
ADVERBS = [
    "朝",
    "午後",
    "昨日",
    "明日",
    "今日",
    "来年",
    "一緒に",
    "もう",
    "まだ",
    "今",
    "昼",
    "何時",
    "なかなか",
]
NEGATIVE_ADVERBS = ["何も", "誰も", "誰にも", "どこにも", "一度も", "一言も", "ちっとも", "決して"]
NUMBERS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]
COUNTERS = ["人", "冊", "杯", "つ", "円", "時間", "本", "個", "枚", "台"]
GODAN = {
    "う": ("わ", "い", "え", "お", "って", "った"),
    "く": ("か", "き", "け", "こ", "いて", "いた"),
    "ぐ": ("が", "ぎ", "げ", "ご", "いで", "いだ"),
    "す": ("さ", "し", "せ", "そ", "して", "した"),
    "つ": ("た", "ち", "て", "と", "って", "った"),
    "ぬ": ("な", "に", "ね", "の", "んで", "んだ"),
    "ぶ": ("ば", "び", "べ", "ぼ", "んで", "んだ"),
    "む": ("ま", "み", "め", "も", "んで", "んだ"),
    "る": ("ら", "り", "れ", "ろ", "って", "った"),
}


@dataclass(frozen=True)
class Inflection:
    plain: str
    stem: str
    negative: str
    conditional: str
    volitional: str
    te: str
    past: str
    passive: str
    potential: str
    causative: str


def inflect(lemma: str, kind: str) -> Inflection:
    if kind == "godan":
        root = lemma[:-1]
        a, i, e, o, te, past = GODAN[lemma[-1]]
        if lemma == "行く":
            te, past = "って", "った"
        return Inflection(
            lemma,
            root + i,
            "ない" if lemma == "ある" else root + a + "ない",
            root + e + "ば",
            root + o + "う",
            root + te,
            root + past,
            root + a + "れる",
            root + e + "る",
            root + a + "せる",
        )
    if kind == "ichidan":
        root = lemma[:-1]
        return Inflection(
            lemma,
            root,
            root + "ない",
            root + "れば",
            root + "よう",
            root + "て",
            root + "た",
            root + "られる",
            root + "られる",
            root + "させる",
        )
    if kind == "suru":
        root = lemma[:-2]
        return Inflection(
            lemma,
            root + "し",
            root + "しない",
            root + "すれば",
            root + "しよう",
            root + "して",
            root + "した",
            root + "される",
            root + "できる",
            root + "させる",
        )
    if kind == "kuru":
        return Inflection(
            "来る",
            "来",
            "来ない",
            "来れば",
            "来よう",
            "来て",
            "来た",
            "来られる",
            "来られる",
            "来させる",
        )
    raise ValueError(kind)


def verb_forms(verb: Inflection) -> dict[str, set[str]]:
    neg = verb.negative[:-1]
    return {
        "plain_pos": {verb.plain, verb.past, verb.volitional},
        "plain_neg": {verb.negative, neg + "かった"},
        "polite_pos": {verb.stem + "ます", verb.stem + "ました", verb.stem + "ましょう"},
        "polite_neg": {verb.stem + "ません", verb.stem + "ませんでした"},
        "te_pos": {verb.te},
        "te_neg": {neg + "くて", verb.negative + "で"},
        "cond_pos": {verb.conditional, verb.past + "ら"},
        "cond_neg": {neg + "ければ", neg + "かったら"},
        "stem_pos": {verb.stem},
    }


def adjective_forms(lemma: str) -> dict[str, set[str]]:
    stem = lemma[:-1]
    return {
        "plain_pos": {lemma, stem + "かった"},
        "plain_neg": {stem + "くない", stem + "くなかった"},
        "polite_pos": {lemma + "です", stem + "かったです"},
        "polite_neg": {stem + "くないです", stem + "くなかったです", stem + "くありません"},
        "te_pos": {stem + "くて"},
        "te_neg": {stem + "くなくて"},
        "cond_pos": {stem + "ければ", stem + "かったら"},
        "cond_neg": {stem + "くなければ", stem + "くなかったら"},
    }


def build_lexicon() -> dict[str, set[str]]:
    lex: dict[str, set[str]] = defaultdict(set)
    for key, values in {
        "N": NOUNS,
        "DET": DET,
        "ADV": ADVERBS,
        "NEG_ADV": NEGATIVE_ADVERBS,
        "NA": NA_ADJECTIVES,
        "WH": ["誰", "どこ", "何"],
        "NUM": NUMBERS,
        "COUNTER": COUNTERS,
        "COP_plain_pos": ["だ", "だった"],
        "COP_plain_neg": ["ではない", "ではなかった", "じゃない", "じゃなかった"],
        "COP_polite_pos": ["です", "でした"],
        "COP_polite_neg": ["ではありません", "ではありませんでした"],
        "COP_te_pos": ["で"],
        "COP_te_neg": ["ではなくて"],
        "COP_cond_pos": ["なら", "だったら"],
        "COP_cond_neg": ["ではなければ", "ではなかったら"],
    }.items():
        lex[key].update(values)

    def update(prefix: str, forms: dict[str, set[str]]) -> None:
        for category, words in forms.items():
            lex[f"{prefix}_{category}"].update(words)

    for (kind, valency), lemmas in VERBS.items():
        for lemma in lemmas:
            base = inflect(lemma, kind)
            inflections = (
                (valency, base),
                ("I", inflect(base.passive, "ichidan")),
                (valency, inflect(base.potential, "ichidan")),
                ("T", inflect(base.causative, "ichidan")),
            )
            for case, forms in inflections:
                update(f"V{case}", verb_forms(forms))
                update(f"V{case}", adjective_forms(forms.stem + "たい"))

    for lemma in I_ADJECTIVES:
        update("A", adjective_forms(lemma))
        lex["ADV"].add(lemma[:-1] + "く")
        lex["NA"].add(lemma[:-1] + "そう")
    lex["A_plain_neg"].update(("ない", "なかった"))
    lex["A_polite_neg"].update(("ないです", "ありません", "ありませんでした"))
    for lemma, kind in (
        ("いる", "ichidan"),
        ("しまう", "godan"),
        ("おく", "godan"),
        ("みる", "ichidan"),
    ):
        update("AUX", verb_forms(inflect(lemma, kind)))
    lex["AUX_plain_pos"].add("ください")
    update("COMPOUND", verb_forms(inflect("続ける", "ichidan")))
    update("COMPOUND", verb_forms(inflect("続く", "godan")))
    return dict(lex)
