import re
from functools import cache
from unicodedata import normalize

from ..mandarin.lexicon import (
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

JA_CLOSED = {
    "NOM": "が",
    "TOPIC": "は も しか",
    "ACC": "を しか",
    "DAT": "に へ",
    "OBL": "から まで で と",
    "ADP": "に へ から まで で と より について によって",
    "GEN": "の",
    "COUNTLINK": "の",
    "FINAL": "か ね よ な ぞ かな ですね だね",
    "TIME": "今日 明日 昨日 今朝 午後 今夜 先週 来週 毎日 夕方 今 来月 昨夜 去年 今年",
    "DET": "この その あの こんな そんな あんな どの 各 全ての",
    "PRON": "私 わたし 僕 ぼく 俺 あなた 彼 彼女 彼ら それ これ あれ どれ これら",
    "WH": "誰 だれ 何 なに どこ いつ どう どちら どうして なぜ",
    "NCOORD": "と や および",
    "COORD": "そして しかし また でも",
    "COMMA": "、 ， ,",
    "COPULA": "だ です だった でした ではない じゃない である",
    "ADV": "すぐ ゆっくり よく たまに 一緒に いつも しばらく まだ もう 必ず かなり おそらく",
    "DEG": "とても 非常に すごく かなり 少し もっと あまり こんなに",
    "REPORT": "言う 言った 思う 思った 尋ねた 聞いた 知っている 考えている",
    "COMP": "と こと の",
    "CL": "人 名 匹 頭 羽 台 枚 冊 本 個 つ 回 杯 歳",
    "RESULT": "く に",
}

ZH_CLOSED = {
    "ADP": "在 对 到 往 向 跟 从 离 为 给",
    "PREP_VERB": "在 对 到 往 向 跟 从 给",
    "GEN": "的",
    "RELINK": "的",
    "FINAL": "了 吗 呢 吧 啊",
    "DET": "这 那 哪 这些 那些 每 所有",
    "WHDET": "哪 什么",
    "WH": "谁 什么 哪儿 哪里",
    "WHADV": "什么时候 为什么 怎么",
    "NCOORD": "和 跟 或",
    "COORD": "和 而且 但是 然后 再",
    "COMMA": "、 ， ,",
    "ASPECT": "了 着 过",
    "ADV": "已经 正在 正 一直 也 都 常常 还 又 再 先 才 只 一起 就 没有",
    "DEG": "很 真 太 挺 更 非常 比较 有点",
    "MOD": "能 会 想 应该 可以 要 愿意 必须",
    "ASPAUX": "正 正在 在",
    "NEG": "不 没 没有 别",
    "COPULA": "是 有 没有 不是",
    "REPORT": "说 觉得 知道 发现 问 以为 听说",
    "PASSMARK": "被 让 叫",
    "DISPOSAL": "把 将",
    "GO": "去 到 来",
    "LOC_SUFFIX": "里 外面 里面 附近 前面",
    "MEASURE": "个",
    "HOUR": "小时",
    "ATTITUDE": "有点 很",
    "RESULT": "完 好 清楚 错 干净 到 出来 走 起来 坏 着 见",
    "DEGREE": "得",
}
JA_NOUNS = re.compile(r"[一-鿿ァ-ヺー]{1,12}(?:さん|ちゃん|たち|ども)?")
JA_NUMS = re.compile(r"[0-9一二三四五六七八九十百千万何数]+")
JA_PATTERN = re.compile(
    r"(?=(?P<verb>[一-鿿ァ-ヺー]{1,6}[ぁ-ん]{0,3}?"
    r"(?:てい(?:る|た|ます|ました)|でい(?:る|た|ます|ました)|"
    r"なかった|ませんでした|ました|ません|ない|ます|なさい|"
    r"れば|られる|られた|される|された|たい|たかった|"
    r"んだ|った|いた|いだ|して|した|て|で|た|だ|る|く|ぐ|す|つ|ぬ|ぶ|む|う)))"
)
JA_INTRANSITIVE = re.compile(r"^(?:走|歩|寝|起|咲|行|来|帰|消|壊れ|泳|休|待|転|入|出|立|座|降)")
JA_PASSIVE = re.compile(r"(?:られ|され|まれ|かれ|われ|ばれ|たれ|がれ|なれ|れた)")
JA_ADJ = re.compile(r"[一-鿿]{1,5}[ぁ-ん]{0,3}(?:い|かった|くない|な)(?=$|[がはをのにでと人物])")
JA_COMMON_NOUNS = (
    "お金",
    "お茶",
    "お菓子",
    "ご飯",
    "りんご",
    "みかん",
    "ひと",
    "ひとり",
    "ともだち",
    "子ども",
    "こども",
    "お母さん",
    "お父さん",
    "机",
    "本",
    "学生",
    "先生",
    "赤",
    "鞄",
)
JA_COMMON_ADJECTIVES = (
    "いい",
    "良い",
    "よい",
    "悪い",
    "大きい",
    "小さい",
    "高い",
    "安い",
    "面白い",
    "難しい",
    "きれい",
    "静か",
    "好き",
    "嫌い",
    "便利",
    "有名",
    "親切",
    "元気",
    "新しい",
    "古い",
    "大きな",
    "小さな",
    "おいしい",
    "おもしろい",
)


@cache
def mandarin() -> dict[str, set[str]]:
    table = {name: set(terms.split()) for name, terms in ZH_CLOSED.items()}
    table.update(
        {
            "NBAR": set(
                (*PEOPLE, *OBJECTS, *PLACES, "老师", "学生", "司机", "书", "家", "水", "东西")
            ),
            "PROPER": set(NAMES) - {"我", "他", "她"},
            "PRON": {"我", "他", "她", "我们", "你", "你们", "他们", "大家", "自己", "有人"},
            "NUM": set(NUMBER),
            "CL": set(CLASSIFIER),
            "PLACE": set(PLACES),
            "ACTIVITY": set(INTRANSITIVE) - {"回来", "出发", "到达", "出现"},
            "TIME": set(TIMES),
            "ADJ": set((*ADJECTIVES, "着急", "认真")),
            "VT": set(
                (
                    *TRANSITIVE,
                    "给",
                    "送",
                    "让",
                    "喜欢",
                    "修",
                    "修好",
                    "等",
                    "找到",
                    "弄",
                    "找到",
                    "拿来",
                    "拿去",
                    "拿到",
                    "看完",
                    "等着",
                    "写完",
                    "拿走",
                    "等",
                    "给",
                    "带",
                    "准备",
                    "收到",
                )
            ),
            "VI": set((*INTRANSITIVE, "坐", "走", "站", "回来", "等", "等着", "笑", "来了")),
            "VD": {"给", "送", "给了", "送了", "拿来"},
        }
    )
    table["V"] = table["VT"] | table["VI"]
    table.update({f"COUNT_{head}": set(nouns) for head, nouns in CLASSIFIER.items()})
    return table


def japanese(text: str) -> dict[str, set[str]]:
    table = {name: set(terms.split()) for name, terms in JA_CLOSED.items()}
    nouns = {match[0] for match in JA_NOUNS.finditer(text)}
    table["NBAR"] = nouns | {word for word in JA_COMMON_NOUNS if word in text}
    table["ADJ"] = {match[0] for match in JA_ADJ.finditer(text)}
    table["ADJ"].update(word for word in JA_COMMON_ADJECTIVES if word in text)
    table["NUM"] = {match[0] for match in JA_NUMS.finditer(text)}
    verbs = {match["verb"] for match in JA_PATTERN.finditer(text) if "が" not in match["verb"]}
    verbs.update(word for word in table["REPORT"] if word in text)
    table["V"] = verbs
    table["VT"] = {form for form in verbs if not JA_INTRANSITIVE.match(form)}
    table["VI"] = verbs
    table["PASSIVE"] = {form for form in verbs if JA_PASSIVE.search(form)}
    table["VC"] = table["REPORT"]
    return table


def analysis(language: str, sentence: str) -> tuple[str, dict[str, set[str]]]:
    text = normalize("NFKC", "".join(sentence.split())).strip().rstrip("。.!?！？")
    return text, japanese(text) if language == "ja" else mandarin()
