import re

from .frames import INTRANSITIVE, JA_CASE_BOUNDARY, Role
from .nominal import PERSON, Nominal, overlaps

JA_NOMINAL_KINDS = {
    PERSON: [
        "子供",
        "子ども",
        "こども",
        "学生",
        "生徒",
        "先生",
        "教師",
        "友達",
        "友人",
        "乗客",
        "弟",
        "妹",
        "男",
        "女",
        "人",
        "男性",
        "女性",
    ],
    Nominal.ANIMAL: [
        "猫",
        "ネコ",
        "犬",
        "イヌ",
        "魚",
        "馬",
        "牛",
        "鳥",
        "鹿",
        "虫",
        "蝶",
        "ペット",
    ],
    Nominal.VOLUME: ["本", "書籍", "文庫", "雑誌", "漫画", "マンガ", "小説", "教科書", "ノート"],
}
JA_COUNTERS = {"人": PERSON, "名": PERSON, "匹": Nominal.ANIMAL, "冊": Nominal.VOLUME}
JA_HEADS = {noun: kind for kind, nouns in JA_NOMINAL_KINDS.items() for noun in nouns}
JA_NUMBER = r"[0-9０-９一二三四五六七八九十百千数]+"
JA_NOUN = "|".join(sorted(JA_HEADS, key=lambda noun: (-len(noun), noun)))
JA_COUNTER_PHRASE = re.compile(
    rf"{JA_NUMBER}(?P<counter>[人名匹冊])の(?P<head>{JA_NOUN})(?=[がはをにへとでのも、。！？]|$)"
)
JA_CASE_HEAD = re.compile(rf"(?P<head>{JA_NOUN})(?=[がを])")
JA_FLOATING_COUNTER = re.compile(
    rf"(?P<head>{JA_NOUN})[がを](?:[一-龯ァ-ヿー]{{1,8}}(?:で|に|から))?"
    rf"(?P<number>{JA_NUMBER})(?P<counter>[人名匹冊])(?=[一-龯ァ-ヿ]|[、。！？]|$)"
)


def licenses_classifier(text: str) -> bool:
    for match in JA_COUNTER_PHRASE.finditer(text):
        counter = JA_COUNTERS[match["counter"]]
        if counter != PERSON and not overlaps(JA_HEADS[match["head"]], counter):
            return False
    for clause in JA_CASE_BOUNDARY.split(text):
        for match in JA_FLOATING_COUNTER.finditer(clause):
            counter = JA_COUNTERS[match["counter"]]
            possible_heads = JA_CASE_HEAD.finditer(clause[: match.start("number")])
            if not any(overlaps(JA_HEADS[head["head"]], counter) for head in possible_heads):
                return False
    return True


I_PROPERTIES = (
    "多",
    "少",
    "安",
    "高",
    "長",
    "短",
    "大き",
    "小さ",
    "白",
    "広",
    "寒",
    "暑",
    "青",
    "強",
    "弱",
    "難し",
    "忙し",
    "古",
    "新し",
    "面白",
    "悪",
    "楽し",
    "明る",
    "狭",
    "おいし",
    "美味し",
    "良",
    "よ",
    "痛",
    "深",
    "汚",
    "赤",
    "太",
    "細",
    "美し",
    "怖",
    "遠",
    "近",
    "軽",
    "重",
    "温か",
    "暖か",
    "涼し",
    "冷た",
    "熱",
    "速",
    "遅",
    "眠",
    "うるさ",
    "優し",
    "やさし",
    "嬉し",
    "悲し",
)
NA_PROPERTIES = (
    "綺麗",
    "きれい",
    "静か",
    "しずか",
    "賑やか",
    "にぎやか",
    "有名",
    "丈夫",
    "急",
)


def stem_pattern(stems: tuple[str, ...]) -> str:
    return "(?:" + "|".join(sorted(stems, key=lambda stem: (-len(stem), stem))) + ")"


I_STEM = stem_pattern(I_PROPERTIES)
NA_STEM = stem_pattern(NA_PROPERTIES)
BEFORE_PROPERTY = r"(?<![一-龯ァ-ヿー])"
PROPERTY_COPULA = r"だ(?:った)?(?=$|[、。！？]|[よねか])"
PROPERTY_BOUNDARY = r"(?=$|[、。！？])"
PROPERTY_MODIFIER_HEAD = r"(?=[一-龯ァ-ヿー])"
BAD_PROPERTY_FORM = re.compile(
    BEFORE_PROPERTY
    + r"(?:"
    + I_STEM
    + rf"(?:(?:い|かった|くない){PROPERTY_COPULA}|い(?:かった|ない|なかった){PROPERTY_BOUNDARY}"
    + rf"|(?:い|く)な{PROPERTY_MODIFIER_HEAD}|(?:い|かった)の{PROPERTY_MODIFIER_HEAD})"
    + "|"
    + NA_STEM
    + rf"(?:(?:だ|の|なに){PROPERTY_MODIFIER_HEAD}|(?:い|くない){PROPERTY_BOUNDARY}))"
)
PROPERTY_PREDICATE = re.compile(
    BEFORE_PROPERTY + I_STEM + r"(?:い|かった|くない|くなかった)(?:です|でしょう|だろう)?[よねか]?$"
)
OBJECT_BEFORE_PROPERTY = re.compile(r"[一-龯ァ-ヿー]を[ぁ-ん]{0,3}$")
PROPERTY_LINKER = re.compile(r"(?:ても|たら|なら(?:ば)?|れば|ので|とき|時)[、,]?|[、。！？]")


def licenses_property(text: str) -> bool:
    if BAD_PROPERTY_FORM.search(text):
        return False
    local = PROPERTY_LINKER.split(text)[-1]
    predicate = PROPERTY_PREDICATE.search(local)
    if predicate and OBJECT_BEFORE_PROPERTY.search(local[: predicate.start()]):
        return INTRANSITIVE.licenses([Role.OBJECT])
    return True


CASE_COLLISION = re.compile(r"[がをへ][をへ]|[をへにで]が|[にで]を|[をへ]に")
CASE_BOUNDARY_COLLISION = re.compile(r"(?:がに|をで)(?=[一-龯ァ-ヿ、]|ください|$)")
DOUBLE_OBJECT = re.compile(r"のを[一-龯ァ-ヿー]+を[^てで、。]*$")
CONVERB_CASE = re.compile(r"[いきぎしちにびみりっん]て[がをへ]")
POLITE_COLLISION = re.compile(
    r"(?:ました|ください)(?:た|ます)|(?:ます|です)た"
    r"|(?:です|ました|ます)を(?:か|だ|$)"
    r"|(?:[るうくぐつぬぶむ]|(?<!ま)す)ま(?:す|した|せん)"
)
ADJECTIVE_COLLISION = re.compile(r"ないか(?:った|ろ)|いく(?:な[るっり]|す[るりっ]|した)")
PREDICATE_CASE = re.compile(r"の[はが][^、。]+[がを](?:だ|だった|です|でした)(?:よ|ね)?$")
ASSERTION_END = re.compile(r"[いうくぐすつぬぶむるたんだれえかねよわぞさなろ]$")
NA_ENDING = re.compile(r"い(?:です|だ|だった|でした)?$")


CLAUSE_CONSTRAINTS = (
    CASE_COLLISION,
    CASE_BOUNDARY_COLLISION,
    DOUBLE_OBJECT,
    CONVERB_CASE,
    POLITE_COLLISION,
    ADJECTIVE_COLLISION,
    PREDICATE_CASE,
)
NOMINAL_FRAGMENT = re.compile(r"(?:[るうくぐすつぬぶむた]|ない)[一-龯ァ-ヿ][一-龯ァ-ヿー]*$")
REDUNDANT_NOMINALIZER = re.compile(r"[るうくぐすつぬぶむ]のことができ")


class Japanese:
    def __init__(self, na_adjectives: list[str], i_adjectives: list[str]) -> None:
        self.na_adjectives = frozenset(na_adjectives)
        self.i_adjectives = frozenset(i_adjectives)
        self.na_endings = tuple(na_adjectives)
        self.max_stem = max(map(len, self.na_adjectives | self.i_adjectives), default=0)

    def licenses_adjective_ending(self, text: str) -> bool:
        ending = NA_ENDING.search(text)
        if ending:
            boundary = ending.start()
            for length in range(min(self.max_stem, boundary), 0, -1):
                stem = text[boundary - length : boundary]
                if stem in self.i_adjectives:
                    return True
                if stem in self.na_adjectives:
                    return False
        return True

    def accepts(self, sentence: str) -> bool:
        text = "".join(sentence.split()).rstrip("。！？?!」")
        if text.endswith("な") and text[:-1].endswith(self.na_endings):
            return False
        return (
            licenses_property(text)
            and licenses_classifier(text)
            and not REDUNDANT_NOMINALIZER.search(text)
            and (NOMINAL_FRAGMENT.search(text) or ASSERTION_END.search(text)) is not None
            and not any(rule.search(text) for rule in CLAUSE_CONSTRAINTS)
            and self.licenses_adjective_ending(text)
        )
