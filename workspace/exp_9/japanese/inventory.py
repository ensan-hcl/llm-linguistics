from collections import defaultdict

from .morphology import Inflection, adjective_forms, inflect, verb_forms

NOUN_GROUPS = {
    "PLACE": [
        "あそこ",
        "ここ",
        "そこ",
        "どこか",
        "バス",
        "上",
        "下",
        "世界",
        "交差点",
        "京都",
        "会社",
        "公園",
        "台所",
        "図書館",
        "国",
        "坂",
        "場所",
        "外",
        "大学",
        "大阪",
        "学校",
        "家",
        "山",
        "川",
        "店",
        "庭",
        "建物",
        "教室",
        "新幹線",
        "日本",
        "東京",
        "森",
        "橋",
        "海",
        "海外",
        "海岸",
        "町",
        "病院",
        "空",
        "窓口",
        "自転車",
        "車",
        "近く",
        "近所",
        "途中",
        "道",
        "道路",
        "部屋",
        "電車",
        "駅",
    ],
    "VEHICLE": [
        "バス",
        "新幹線",
        "自転車",
        "車",
        "電車",
    ],
    "SURFACE": [
        "地図",
        "壁",
        "机",
        "窓",
        "紙",
    ],
    "INSTRUMENT": [
        "カメラ",
        "鉛筆",
    ],
    "BOOK": [
        "本",
    ],
    "TIME": [
        "一日",
        "一時間",
        "今",
        "今夜",
        "今年",
        "今日",
        "今朝",
        "何時",
        "分",
        "午前",
        "午後",
        "夕方",
        "夜",
        "明日",
        "昔",
        "春",
        "昨日",
        "昼",
        "時間",
        "朝",
        "来年",
        "来月",
        "来週",
        "秒",
        "週末",
    ],
    "EVENT": [
        "仕事",
        "休み",
        "会話",
        "会議",
        "夕食",
        "夜ご飯",
        "旅行",
        "昼食",
        "朝ご飯",
        "朝食",
        "約束",
        "話",
        "説明",
        "質問",
    ],
    "HUMAN": [
        "両親",
        "人",
        "人々",
        "会員",
        "作家",
        "兄",
        "先生",
        "医者",
        "友人",
        "友達",
        "同僚",
        "女",
        "女性",
        "妹",
        "子",
        "子ども",
        "子供",
        "学生",
        "客",
        "家族",
        "店員",
        "弟",
        "彼",
        "彼女",
        "方",
        "母",
        "父",
        "生徒",
        "田中さん",
        "男",
        "男性",
        "祖母",
        "祖父",
        "私",
        "誰か",
        "赤ちゃん",
        "駅員",
    ],
    "ANIMAL": [
        "犬",
        "猫",
        "魚",
        "鳥",
    ],
    "OTHER": [
        "お茶",
        "お金",
        "かばん",
        "こと",
        "ご飯",
        "ため",
        "もの",
        "りんご",
        "コーヒー",
        "パソコン",
        "パン",
        "メモ",
        "予定",
        "何か",
        "傘",
        "光",
        "写真",
        "切符",
        "別",
        "名前",
        "問題",
        "塩",
        "天気",
        "宿題",
        "布団",
        "意味",
        "手紙",
        "手袋",
        "携帯",
        "文",
        "文字",
        "料理",
        "新聞",
        "方法",
        "方言",
        "日本語",
        "映像",
        "映画",
        "時計",
        "服",
        "木",
        "木の葉",
        "林檎",
        "果物",
        "桜",
        "椅子",
        "歌",
        "気温",
        "水",
        "漢字",
        "牛乳",
        "理由",
        "目的",
        "眼鏡",
        "砂糖",
        "空気",
        "答え",
        "箱",
        "米",
        "紅茶",
        "結果",
        "絵",
        "肉",
        "花",
        "荷物",
        "言葉",
        "言語",
        "記憶",
        "財布",
        "買い物",
        "資料",
        "野菜",
        "鍵",
        "雨",
        "雪",
        "雲",
        "電話",
        "電話番号",
        "靴",
        "鞄",
        "音",
        "音楽",
        "風",
        "食べ物",
    ],
}


RECIPIENT_EXTRAS = [
    "会社",
    "図書館",
    "大学",
    "学校",
    "店",
    "病院",
]


# Q marks quotation-taking roots that retain their frame under potential and causative.
VERB_GROUPS = {
    ("godan", "C"): [
        "分かる",
    ],
    ("godan", "E"): [
        "ある",
    ],
    ("godan", "G"): [
        "着く",
    ],
    ("godan", "I"): [
        "なる",
        "休む",
        "会う",
        "住む",
        "光る",
        "動く",
        "勝つ",
        "咲く",
        "困る",
        "変わる",
        "太る",
        "始まる",
        "座る",
        "急ぐ",
        "暮らす",
        "曲がる",
        "止まる",
        "死ぬ",
        "残る",
        "決まる",
        "治る",
        "泣く",
        "減る",
        "眠る",
        "積もる",
        "立つ",
        "笑う",
        "終わる",
        "続く",
        "見つかる",
        "起こる",
        "進む",
        "遊ぶ",
        "違う",
        "閉まる",
        "開く",
        "降る",
        "集まる",
        "驚く",
        "鳴く",
    ],
    ("godan", "K"): [
        "学ぶ",
    ],
    ("godan", "M"): [
        "乗る",
        "入る",
        "戻る",
        "返る",
    ],
    ("godan", "P"): [
        "帰る",
        "歩く",
        "泳ぐ",
        "渡る",
        "登る",
        "行く",
        "走る",
        "飛ぶ",
    ],
    ("godan", "Q"): [
        "思う",
        "書く",
        "知る",
        "聞く",
        "言う",
        "話す",
    ],
    ("godan", "T"): [
        "作る",
        "使う",
        "冷ます",
        "出す",
        "切る",
        "取る",
        "叩く",
        "呼ぶ",
        "売る",
        "引く",
        "待つ",
        "打つ",
        "払う",
        "押す",
        "拾う",
        "持つ",
        "探す",
        "撮る",
        "望む",
        "歌う",
        "残す",
        "洗う",
        "消す",
        "測る",
        "焼く",
        "直す",
        "磨く",
        "結ぶ",
        "置く",
        "習う",
        "触る",
        "誘う",
        "読む",
        "買う",
        "選ぶ",
        "飲む",
    ],
    ("godan", "W"): [
        "通る",
    ],
    ("godan", "X"): [
        "渡す",
        "貸す",
        "返す",
        "送る",
        "運ぶ",
    ],
    ("ichidan", "E"): [
        "いる",
    ],
    ("ichidan", "I"): [
        "冷える",
        "吠える",
        "増える",
        "壊れる",
        "寝る",
        "泣ける",
        "消える",
        "生まれる",
        "疲れる",
        "痩せる",
        "落ちる",
        "覚める",
        "負ける",
        "起きる",
        "遅れる",
        "過ぎる",
    ],
    ("ichidan", "L"): [
        "聞こえる",
        "見える",
    ],
    ("ichidan", "P"): [
        "出る",
        "降りる",
    ],
    ("ichidan", "Q"): [
        "伝える",
        "教える",
        "決める",
        "確かめる",
        "答える",
        "考える",
        "見る",
    ],
    ("ichidan", "T"): [
        "借りる",
        "入れる",
        "助ける",
        "受ける",
        "変える",
        "始める",
        "忘れる",
        "捨てる",
        "止める",
        "比べる",
        "温める",
        "片付ける",
        "終える",
        "続ける",
        "覚える",
        "調べる",
        "諦める",
        "閉じる",
        "閉める",
        "開ける",
        "集める",
        "食べる",
    ],
    ("ichidan", "X"): [
        "届ける",
        "見せる",
    ],
    ("kuru", "M"): [
        "来る",
    ],
    ("suru", "G"): [
        "到着する",
    ],
    ("suru", "I"): [
        "旅行する",
        "留学する",
        "電話する",
    ],
    ("suru", "K"): [
        "勉強する",
        "研究する",
    ],
    ("suru", "M"): [
        "来日する",
    ],
    ("suru", "P"): [
        "出発する",
    ],
    ("suru", "Q"): [
        "確認する",
        "説明する",
        "質問する",
    ],
    ("suru", "R"): [
        "結婚する",
    ],
    ("suru", "T"): [
        "する",
        "修理する",
        "掃除する",
        "料理する",
        "準備する",
        "調査する",
    ],
    ("suru", "W"): [
        "散歩する",
    ],
}


WORD_GROUPS = {
    "ADJ": [
        "いい",
        "おいしい",
        "丸い",
        "低い",
        "冷たい",
        "古い",
        "多い",
        "大きい",
        "太い",
        "嬉しい",
        "安い",
        "寒い",
        "小さい",
        "少ない",
        "広い",
        "弱い",
        "強い",
        "忙しい",
        "怖い",
        "悪い",
        "悲しい",
        "新しい",
        "早い",
        "明るい",
        "暑い",
        "暗い",
        "楽しい",
        "正しい",
        "浅い",
        "涼しい",
        "深い",
        "温かい",
        "狭い",
        "珍しい",
        "甘い",
        "痛い",
        "白い",
        "眠い",
        "短い",
        "細い",
        "良い",
        "若い",
        "赤い",
        "軽い",
        "辛い",
        "近い",
        "速い",
        "遅い",
        "遠い",
        "重い",
        "長い",
        "難しい",
        "青い",
        "面白い",
        "高い",
        "黄色い",
        "黒い",
    ],
    "ADJ_STAT": [
        "ほしい",
    ],
    "NA_BASE": [
        "きれい",
        "丁寧",
        "丈夫",
        "不便",
        "不思議",
        "便利",
        "健康",
        "元気",
        "十分",
        "危険",
        "大切",
        "大変",
        "安全",
        "幸せ",
        "必要",
        "急",
        "暇",
        "有名",
        "特別",
        "簡単",
        "素敵",
        "自由",
        "複雑",
        "親切",
        "静か",
    ],
    "NA_STAT": [
        "上手",
        "下手",
        "好き",
        "嫌い",
    ],
    "DET": [
        "あの",
        "あんな",
        "この",
        "こんな",
        "その",
        "そんな",
        "どの",
        "各",
        "大きな",
        "小さな",
    ],
    "ADV": [
        "あそこ",
        "あまり",
        "いつ",
        "いつも",
        "かなり",
        "きっと",
        "ここ",
        "しばらく",
        "すぐ",
        "すでに",
        "ずっと",
        "ぜひ",
        "そこ",
        "それから",
        "たくさん",
        "たぶん",
        "たまに",
        "ちょうど",
        "とても",
        "どう",
        "なぜ",
        "ほぼ",
        "まず",
        "まだ",
        "まっすぐ",
        "もう",
        "もうすぐ",
        "もちろん",
        "もっと",
        "ゆっくり",
        "一度",
        "一緒に",
        "一言",
        "今",
        "今日",
        "今朝",
        "何時",
        "午後",
        "少し",
        "明日",
        "昨夜",
        "昨日",
        "昼",
        "時々",
        "朝",
        "本当に",
        "来年",
        "次に",
    ],
    "NPI_FREE": [
        "ちっとも",
        "なかなか",
        "めったに",
        "ろくに",
        "一度も",
        "一言も",
        "少しも",
        "決して",
    ],
    "NPI_INDEX": [
        "どこにも",
        "何も",
        "誰にも",
        "誰も",
    ],
    "SCALE_ADV": [
        "なかなか",
    ],
    "WH": [
        "いつ",
        "どこ",
        "何",
        "誰",
    ],
    "COUNTER": [
        "つ",
        "人前",
        "個",
        "円",
        "分",
        "台",
        "回",
        "年",
        "日",
        "時間",
        "月",
        "本",
        "杯",
        "枚",
        "歳",
        "秒",
    ],
    "COUNTER_MEASURE": [
        "分",
        "回",
        "年",
        "日",
        "時間",
        "月",
        "秒",
    ],
    "COUNTER_HUMAN": [
        "人",
    ],
    "COUNTER_BOOK": [
        "冊",
    ],
    "COUNTER_ANIMAL": [
        "匹",
        "羽",
    ],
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
    "損ねる": "ichidan",
}
STEM_ADJECTIVES = ("やすい", "にくい")
RESULTATIVE = "ある"
OBLIGATION_PREDICATES = {"いける": "ichidan", "なる": "godan"}


def verb_projections(frame: str, forms: Inflection) -> list[tuple[str, dict[str, set[str]]]]:
    transitive = {"T", "Q", "X", "K"}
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
        if frame in transitive or frame in {"P", "W"}:
            projections.append((frame, passive))
        if frame == "Q":
            projections.extend(((frame, potential), (frame, causative)))

    entries = []
    for role, conjugation in dict.fromkeys(projections):
        entries.append(("VX" if role == "Q" else f"V{role}", verb_forms(conjugation)))
        stative = "S" if role in transitive else role
        entries.append((f"V{stative}", adjective_forms(conjugation.stem + "たい")))
    return entries


def lexical_entries() -> dict[str, set[str]]:
    lex: dict[str, set[str]] = defaultdict(set)
    groups = {name: set(words) for name, words in NOUN_GROUPS.items()}
    nouns = set().union(*groups.values())
    places, vehicles = groups["PLACE"], groups["VEHICLE"]
    lex.update({f"N_{name}": words for name, words in groups.items() if name != "OTHER"})
    lex.update(
        {
            "N": nouns,
            "N_MOBILE": (nouns - places) | vehicles,
            "N_LOC": places - vehicles,
            "N_PATH": places | {"窓"},
            "N_RECIPIENT": groups["HUMAN"] | groups["ANIMAL"] | set(RECIPIENT_EXTRAS),
            "N_BEFORE": {"前"},
            "N_AFTER": {"あと", "後"},
        }
    )
    lex.update({tag: set(words) for tag, words in WORD_GROUPS.items()})
    lex["NA"].update(lex.pop("NA_BASE"))
    for key, values in {
        "NUM": ("何",),
        "DIGIT": set("0123456789０１２３４５６７８９"),
        "KANJI_DIGIT": set("一二三四五六七八九"),
        "COP_plain_pos": ("だ", "だった", "である"),
        "COP_nonpast_pos": ("だ", "である"),
        "COP_plain_neg": ("ではない", "ではなかった", "じゃない", "じゃなかった"),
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

    for (kind, frame), words in VERB_GROUPS.items():
        for lemma in words:
            forms = inflect(lemma, kind)
            for prefix, entries in verb_projections(frame, forms):
                update(prefix, entries)
            if lemma == RESULTATIVE:
                existential = verb_forms(forms)
                polite_negative = existential["polite_neg"]
                polite_negative.update(("ないです", "なかったです"))
                lex["VE_polite_neg"].update(polite_negative)
                update("ARU", existential)

    for lemma in lex.pop("ADJ"):
        update("A", adjective_forms(lemma))
        if lemma != "いい":
            lex["NA"].add(lemma[:-1] + "そう")
        lex["ADV"].add("よく" if lemma == "いい" else lemma[:-1] + "く")
    for lemma in lex.pop("ADJ_STAT"):
        update("A_STAT", adjective_forms(lemma))
        lex["ADV"].add(lemma[:-1] + "く")
    for lemma, kind in AUXILIARIES.items():
        forms = inflect(lemma, kind)
        prefix = "RECEIVE" if lemma == "もらう" else "AUX"
        update(prefix, verb_forms(forms))
        update(prefix, adjective_forms(forms.stem + "たい"))
        if lemma != "いる":
            update(prefix, verb_forms(inflect(forms.potential, "ichidan")))
        causative = inflect(forms.causative, "ichidan")
        update("AUX_CAUS", verb_forms(causative))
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
    for form, words in verb_forms(inflect("いる", "ichidan")).items():
        lex.setdefault(f"AUX_{form}", set()).update(
            word[1:] for word in words if len(word) > 1 and word.startswith("い")
        )
    return dict(lex)
