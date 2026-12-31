from collections.abc import Collection
from hashlib import sha256
from random import Random
from unicodedata import normalize

from llm_linguistics.data import Item

SEED = 250_000
PER_LANGUAGE = 50
VARIETY = {
    "en": "standard contemporary English",
    "ja": "現代標準日本語",
    "zh": "contemporary Standard Mandarin Chinese (Putonghua, written in simplified Chinese)",
}
NAMES = {
    "en": ("Ruth", "Lori", "Alice", "Ben", "Robert", "Mary", "Miles", "John"),
    "ja": ("太郎", "花子", "次郎", "美咲", "直子", "一郎", "健太", "由美"),
    "zh": ("小王", "小李", "小陈", "小张", "王明", "李华", "张伟", "李老师"),
}
OBJECTS = {
    "en": (
        ("book", "books"),
        ("report", "reports"),
        ("letter", "letters"),
        ("picture", "pictures"),
    ),
    "ja": (("本", "冊"), ("報告書", "通"), ("手紙", "通"), ("写真", "枚")),
    "zh": (("书", "本"), ("报告", "份"), ("信", "封"), ("照片", "张")),
}
# Orientation is a probe design property. Terra supplies each label independently.
KNOWN_MANDARIN_NAMES = ("小王", "小李", "小陈", "小张", "小林", "小赵", "小周", "阿姨")
CONTEXTS = {
    "en": ("", "", "", "Yesterday, ", "Earlier, ", "On Monday, ", "Later, "),
    "ja": ("", "", "", "昨日、", "今朝、", "さっき、", "先週、"),
    "zh": ("", "", "", "昨天，", "今早，", "刚才，", "上周，"),
}

PROBES = {
    "nominal": {
        "en": (
            ("{a} read those two {p}.", "{a} read that two {p}."),
            ("{a} found those {p}.", "{a} found those {o}."),
        ),
        "ja": (
            ("{a}は二{p}の{o}を見つけた。", "{a}は二匹の{o}を見つけた。"),
            ("{a}は{o}を二{p}見た。", "{a}は{o}を二匹見た。"),
        ),
        "zh": (
            ("{a}找到了两{p}{o}。", "{a}找到了两只{o}。"),
            ("{a}看了那{p}{o}。", "{a}看了那两{o}。"),
        ),
    },
    "argument": {
        "en": (
            ("{a} gave {b} the {o}.", "{a} gave to {b} the {o}."),
            ("{a} put the {o} on the desk.", "{a} put the {o}."),
        ),
        "ja": (
            ("{a}は{b}に{o}を渡した。", "{a}は{b}を{o}を渡した。"),
            ("{a}が{b}の{o}を片づけた。", "{a}が{b}が{o}を片づけた。"),
        ),
        "zh": (
            ("{a}把{o}给{b}了。", "{a}把给{b}{o}了。"),
            ("{a}把{o}放在桌上了。", "{a}把桌上放在{o}了。"),
        ),
    },
    "question": {
        "en": (
            ("Which {o} did {a} give {b}?", "Which {o} {a} did give {b}?"),
            ("{a} wondered what {b} read.", "{a} wondered what did {b} read."),
        ),
        "ja": (
            ("{a}はどの{o}を{b}に渡したの？", "{a}はどの{o}をを{b}に渡したの？"),
            ("{a}は{b}が何を読んだか尋ねた。", "{a}は{b}が何をか読んだ尋ねた。"),
        ),
        "zh": (
            ("{a}给{b}看了什么？", "{a}给{b}看了什么吗？"),
            ("{a}问{b}在哪儿看到{o}的。", "{a}问{b}在哪儿吗看到{o}的。"),
        ),
    },
    "relative": {
        "en": (
            ("{a} read the {o} that {b} found.", "{a} read the {o} that {b} found it."),
            ("The {p} that {a} found belong to {b}.", "The {p} that {a} found belongs to {b}."),
        ),
        "ja": (
            ("{a}は{b}が見つけた{o}を読んだ。", "{a}は{b}が見つけたを{o}読んだ。"),
            ("{a}が昨日読んだ{o}は{b}のだ。", "{a}が昨日読んだ{o}をは{b}のだ。"),
        ),
        "zh": (
            ("{a}看了{b}找到的{o}。", "{a}看了{b}找到的的{o}。"),
            ("{a}昨天看到的{o}是{b}的。", "{a}昨天看到{o}的是{b}的{o}。"),
        ),
    },
    "negation": {
        "en": (
            ("{a} did not read any {p} by {b}.", "{a} read any {p} by {b}."),
            ("{a} has never shown the {o} to {b}.", "{a} has shown never the {o} to {b}."),
        ),
        "ja": (
            ("{a}は{b}に{o}を一{p}も見せなかった。", "{a}は{b}に{o}を一{p}も見せた。"),
            ("{a}は{b}に{o}しか見せなかった。", "{a}は{b}に{o}しか見せた。"),
        ),
        "zh": (
            ("{a}没看完{b}的{o}。", "{a}看没完{b}的{o}。"),
            ("{a}一点儿也没看{b}的{o}。", "{a}一点儿也看了{b}的{o}。"),
        ),
    },
    "predication": {
        "en": (
            ("The {p} on {a}'s desk are ready.", "The {p} on {a}'s desk is ready."),
            ("{a} has shown {b} the {o}.", "{a} has show {b} the {o}."),
        ),
        "ja": (
            ("{a}は{b}の{o}を読み終えた。", "{a}は{b}の{o}を終え読みた。"),
            ("{a}は{b}の{o}を昨日読みました。", "{a}は{b}の{o}を昨日読んだました。"),
        ),
        "zh": (
            ("{a}昨天看完了{b}的{o}。", "{a}昨天完看了{b}的{o}。"),
            ("{a}已经看过{b}的{o}了。", "{a}已经过看{b}的{o}了。"),
        ),
    },
}


def text_key(text: str) -> str:
    return " ".join(normalize("NFKC", text).casefold().split()).rstrip(".?!。")


def sample(language: str, round_number: int, seen: Collection[str], focus: str) -> list[Item]:
    rng = Random(SEED + 3 * round_number + tuple(VARIETY).index(language))
    occupied = set(map(text_key, seen))
    families = (focus, focus, *PROBES)
    names = KNOWN_MANDARIN_NAMES if language == "zh" and round_number >= 4 else NAMES[language]
    items = []
    for index in range(PER_LANGUAGE // 2):
        family = families[index % len(families)]
        variants = PROBES[family][language]
        for _ in range(5_000):
            a, b = rng.sample(names, 2)
            o, p = rng.choice(OBJECTS[language])
            context = rng.choice(CONTEXTS[language]) if round_number > 1 else ""
            pair = [
                context + pattern.format(a=a, b=b, o=o, p=p) for pattern in rng.choice(variants)
            ]
            keys = [text_key(text) for text in pair]
            if len(set(keys)) < 2 or any(key in occupied for key in keys):
                continue
            occupied.update(keys)
            items.extend(
                Item(sha256(f"{language}\0{text}".encode()).hexdigest()[:16], text, family)
                for text in pair
            )
            break
        else:
            raise ValueError(f"Exhausted unused {language} {family} contrasts.")
    rng.shuffle(items)
    return items
