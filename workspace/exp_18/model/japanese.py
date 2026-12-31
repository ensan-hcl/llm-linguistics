import re

from .constructions import Construction
from .frames import INTRANSITIVE, JA_CASE_BOUNDARY, Role
from .japanese_constructions import licenses_clefts, licenses_resultatives
from .nominal import PERSON, Nominal, overlaps
from .text import japanese_clause_text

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
        "父",
        "母",
        "兄",
        "姉",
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
        "魚",
        "虫",
        "蝶",
        "ペット",
    ],
    Nominal.ANIMAL | Nominal.LARGE_ANIMAL: [
        "馬",
        "牛",
        "鹿",
        "羊",
        "犬",
        "イヌ",
        "象",
        "ゾウ",
        "熊",
        "クマ",
    ],
    Nominal.MACHINE: [
        "車",
        "電車",
        "自動車",
        "バス",
        "トラック",
        "飛行機",
        "オートバイ",
        "自転車",
        "パソコン",
        "コンピューター",
        "冷蔵庫",
        "洗濯機",
        "電話機",
    ],
    Nominal.FLAT_OBJECT: ["紙", "写真", "切符", "皿", "葉", "絵", "板", "地図"],
    Nominal.ELONGATED: ["バナナ", "鉛筆", "ペン", "竹", "棒", "柱", "ボトル", "瓶"],
    Nominal.ANIMAL | Nominal.FEATHER_COUNTER: [
        "鳥",
        "ニワトリ",
        "鶏",
        "雀",
        "スズメ",
        "カラス",
        "燕",
        "ツバメ",
        "鳩",
        "ハト",
        "鴨",
        "カモ",
        "鶴",
        "ウサギ",
        "兎",
    ],
    Nominal.VOLUME: ["本", "書籍", "文庫", "雑誌", "漫画", "マンガ", "小説", "教科書", "ノート"],
}
JA_COUNTERS = {
    "人": PERSON,
    "名": PERSON,
    "匹": Nominal.ANIMAL,
    "冊": Nominal.VOLUME,
    "羽": Nominal.FEATHER_COUNTER,
    "頭": Nominal.LARGE_ANIMAL,
    "台": Nominal.MACHINE,
    "枚": Nominal.FLAT_OBJECT,
    "本": Nominal.ELONGATED,
}
JA_HEADS = {noun: kind for kind, nouns in JA_NOMINAL_KINDS.items() for noun in nouns}
JA_COUNTER = "".join(JA_COUNTERS)
JA_NUMBER = r"[0-9一二三四五六七八九十百千数]+"
JA_NOUN = "|".join(sorted(JA_HEADS, key=lambda noun: (-len(noun), noun)))
JA_COUNTER_PHRASE = re.compile(
    rf"{JA_NUMBER}(?P<counter>[{JA_COUNTER}])の(?P<head>{JA_NOUN})(?=[がはをにへとでのも、。！？]|しか|だけ|ほど|ばかり|$)"
)
COUNTER_LINK = re.compile(
    rf"{JA_NUMBER}[{JA_COUNTER}杯つ個](?:な(?=[一-龯ァ-ヿー])|のの(?=[一-龯ァ-ヿー]))"
    rf"|{JA_NUMBER}(?:台|枚|冊){JA_NUMBER}(?:台|枚|冊)"
)
JA_CASE_HEAD = re.compile(rf"(?P<head>{JA_NOUN})(?=[がをは])")
JA_COUNTED_OBJECT = re.compile(r"読|借|買|返|売|眺|見|写|撮|飼|捕|数|重ね|積")
FLOATING_CHOICE = r"(?:[一-龯ァ-ヿー][ぁ-ん]{0,5}[いなの])?[一-龯ァ-ヿー]{1,8}"
FLOATING_ADJUNCT = rf"(?:{FLOATING_CHOICE}(?:で|に|へ|から|の近くで)|すぐ|よく|一緒に)"
ACTOR_COUNTER = re.compile(
    rf"(?<!腹)(?P<number>{JA_NUMBER})(?P<counter>[{JA_COUNTER}杯])"
    rf"(?=(?:{FLOATING_ADJUNCT}){{0,2}}"
    r"(?:遊(?:ぶ|んだ|んでい[るた])|歩(?:く|いた|いてい[るた])|走(?:る|った|ってい[るた])"
    r"|行(?:く|った|かない)|来(?:る|た|ない)|降(?:りる|りた)|乗(?:る|った))"
    r"(?:$|[よねか、。！？]|のを))"
)
JA_FLOATING_COUNTER = re.compile(
    rf"(?P<head>{JA_NOUN})(?P<case>[がをは])(?:{FLOATING_ADJUNCT}){{0,2}}"
    rf"(?P<number>{JA_NUMBER})(?P<counter>[{JA_COUNTER}])(?=[一-龯ァ-ヿ]|[、。！？]|$)"
)


def licenses_classifier(text: str) -> bool:
    if COUNTER_LINK.search(text):
        return False
    for match in JA_COUNTER_PHRASE.finditer(text):
        counter = JA_COUNTERS[match["counter"]]
        if counter != PERSON and not overlaps(JA_HEADS[match["head"]], counter):
            return False
    for clause in JA_CASE_BOUNDARY.split(text):
        for match in ACTOR_COUNTER.finditer(clause):
            if match["counter"] in "冊枚" or (
                match["counter"] == "杯" and match["number"] not in {"一", "1"}
            ):
                return False
        for match in JA_FLOATING_COUNTER.finditer(clause):
            counter = JA_COUNTERS[match["counter"]]
            possible_heads = JA_CASE_HEAD.finditer(clause[: match.start("number")])
            if match["case"] != "を" and JA_COUNTED_OBJECT.match(clause[match.end() :]):
                continue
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
    "ほし",
    "だる",
    "珍し",
    "可愛",
    "暗",
    "硬",
    "固",
    "柔らか",
    "酸っぱ",
    "苦",
    "甘",
    "辛",
    "渋",
    "臭",
    "細か",
    "詳し",
    "厳し",
    "若",
    "恥ずかし",
)
NA_LEXEMES = (
    "おだやか",
    "きれい",
    "げ",
    "しずか",
    "しなやか",
    "すてき",
    "そう",
    "なめらか",
    "にぎやか",
    "やか",
    "丁寧",
    "丈夫",
    "上手",
    "下手",
    "不便",
    "不思議",
    "人気",
    "便利",
    "健やか",
    "元気",
    "和やか",
    "変",
    "大事",
    "大切",
    "大好き",
    "大嫌い",
    "好き",
    "嫌い",
    "安全",
    "平らか",
    "幸せ",
    "強烈",
    "心配",
    "性",
    "明らか",
    "明瞭",
    "有名",
    "柔らか",
    "消極的",
    "清潔",
    "滑らか",
    "熱心",
    "特別",
    "的",
    "真剣",
    "真面目",
    "確か",
    "積極的",
    "穏やか",
    "立派",
    "簡単",
    "素敵",
    "結構",
    "綺麗",
    "緩やか",
    "苦手",
    "複雑",
    "親切",
    "調",
    "豊か",
    "賑やか",
    "軽やか",
    "静か",
    "風",
    "馬鹿",
    "鮮やか",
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


PRODUCTIVE_I_ADJECTIVE = (
    r"(?:(?:[一-龯][ぁ-ん]{0,6}|し|やり|あり|いき)(?:やす|にく|づら|がた)|[一-龯ァ-ヿー]{1,8}っぽ)"
)
PRODUCTIVE_NA_ADJECTIVE = r"(?:[一-龯ァ-ヿー]{1,8}(?:的|風|調))"
LEXICAL_I_STEM = stem_pattern(I_PROPERTIES)
I_STEM = rf"(?:{LEXICAL_I_STEM}|{PRODUCTIVE_I_ADJECTIVE})"
NA_STEM = stem_pattern(NA_PROPERTIES)
BEFORE_PROPERTY = r"(?<![一-龯ァ-ヿー])"

BAD_NA_INFLECTION = re.compile(
    rf"{BEFORE_PROPERTY}(?:{stem_pattern(NA_LEXEMES)}|{PRODUCTIVE_NA_ADJECTIVE})"
    r"(?:だ(?=[一-龯ァ-ヿー])|かっ[たて](?=$|[、。！？一-龯ァ-ヿ]|です|ので|けれど|ながら|から))"
)


PROPERTY_COPULA = r"だ(?:った)?(?=$|[、。！？]|[よねか]|ので|から)"
PROPERTY_BOUNDARY = r"(?=$|[、。！？]|です|けれど|ので|のに|から|ば|とき|時)"
PROPERTY_MODIFIER_HEAD = r"(?=[一-龯ァ-ヿー])"
BAD_PROPERTY_FORM = re.compile(
    BEFORE_PROPERTY
    + r"(?:"
    + I_STEM
    + rf"(?:(?:い|かった|くない){PROPERTY_COPULA}"
    + rf"|(?:い(?:かった|なかった|ない|はない|くない){PROPERTY_BOUNDARY}|いくて)"
    + rf"|(?:い|く)な{PROPERTY_MODIFIER_HEAD}|(?:い|かった)の{PROPERTY_MODIFIER_HEAD})"
    + "|"
    + rf"(?:{NA_STEM}|{PRODUCTIVE_NA_ADJECTIVE})"
    + rf"(?:(?:だ|の|なに){PROPERTY_MODIFIER_HEAD}|(?:い|くない)(?:です)?{PROPERTY_BOUNDARY}))"
)
PROPERTY_PREDICATE = re.compile(
    BEFORE_PROPERTY
    + LEXICAL_I_STEM
    + r"(?:い|かった|くない|くなかった)(?:です|でしょう|だろう)?[よねか]?$"
)
OBJECT_BEFORE_PROPERTY = re.compile(r"[一-龯ァ-ヿー]を[ぁ-ん]{0,3}$")
PROPERTY_LINKER = re.compile(r"(?:ても|たら|なら(?:ば)?|れば|ので|とき|時)[、,]?|[、。！？]")


def licenses_property(text: str) -> bool:
    if BAD_PROPERTY_FORM.search(text) or BAD_NA_INFLECTION.search(text):
        return False
    local = PROPERTY_LINKER.split(text)[-1]
    predicate = PROPERTY_PREDICATE.search(local)
    if predicate and OBJECT_BEFORE_PROPERTY.search(local[: predicate.start()]):
        return INTRANSITIVE.licenses([Role.OBJECT])
    return True


BAD_ADJECTIVAL_NOMINALIZATION = re.compile(rf"{I_STEM}(?:くの|いまで)(?=$|[、。！？])")
CLAUSAL_MOOD = re.compile(
    r"(?:[るうくぐすつぬぶむた]|ない|なかった|[んな]|[一-龯ァ-ヿ]い)"
    r"(?:の(?:かな|かしら)?|こと|もの|わけ|はず|なあ|なぁ)$"
)
IMPERATIVE_END = re.compile(
    r"(?:[一-龯][ぁ-ん]{0,3}[えけげせてねべめれろ]|"
    r"(?:[いきぎしちにびみりっん]て|[いん]で)|なさい|ください|下さい)$"
)
QUESTION_CUE = re.compile(r"(?:誰|だれ|何|なに|どこ|どう|どの|いつ|なぜ|どうして|いくら)")

ASSERTION_END = re.compile(r"[いうくぐすつぬぶむるたんだれえかねよわぞさなろ]$")


TRANSITIVE_CONVERB_FAMILIES = (
    ("読飲頼", "んで", "ま"),
    ("運", "んで", "ば"),
    ("書描磨拭", "いて", "か"),
    ("返貸押消出渡話", "して", "さ"),
    ("拾買洗使", "って", "わ"),
    ("送切取", "って", "ら"),
)
ICHIDAN_TRANSITIVES = ("開け", "閉め", "見", "食べ", "入れ", "教え", "借り", "捨て", "植え")
TRANSITIVE_CONVERB = (
    "|".join(
        rf"[{stems}](?:{affirmative}|{negative_stem}ないで)"
        for stems, affirmative, negative_stem in TRANSITIVE_CONVERB_FAMILIES
    )
    + rf"|{stem_pattern(ICHIDAN_TRANSITIVES)}(?:て|ないで)"
)
CONTROL_AUXILIARY = r"(?:ほし|欲し|もら|貰|いただ|頂|くれ|あげ|や[るっ])"

CASE_SELECTION_EDGE = r"(?=$|[、。！？よねか]|こと|ので|から)"
ARRIVAL_GOAL = r"(?:[一-龯ァ-ヿー]{0,8}(?:駅|学校|大学|病院|図書館|教室|公園|空?港|広場))"
ROUTE = r"(?:道|坂|橋|窓|門|通り|前|周り)"
ROUTE_PLACE = r"(?:廊下|通路)"
LOCATIVE_NOUN = rf"(?:{ARRIVAL_GOAL}|机の上|部屋|バス|電車|車|箱の中)"
ROUTE_VERB = r"(?:歩(?:いた|く|いて)|走(?:った|る|って)|通(?:った|る|って))"


DESIRED_NOMINAL = (
    r"(?:映画|絵|本|手紙|新聞|雑誌|資料|お金|金|水|お茶|料理|野菜|"
    r"パン|ケーキ|ご飯|飲み物|鞄|靴|洋服)"
)


# Appearance takes a predicate stem; reportative そう follows a plain clause.
NOMINAL_EVIDENTIAL_INPUT = stem_pattern((*JA_NOMINAL_KINDS[PERSON], "医者", "会社員"))
HEARSAY_CLAUSE = (
    rf"(?:[一-龯][ぁ-ん]{{0,5}}(?:[っいし]た|[んい]だ|[るくぐすつぬぶむう]|ない)|{I_STEM}い)"
)

NEGATIVE_INFINITIVE_EDGE = r"なくて(?:ください|来(?:た|る)|行(?:った|く)|留学し?(?:た|る))"


DIMENSION_NOMINAL = r"(?:高さ|低さ|重さ|軽さ|長さ|短さ|深さ|浅さ|厚さ|薄さ|広さ|幅|身長|体重)"
MEASURE_UNIT = r"(?:ミリメートル|センチメートル|メートル|センチ|ミリ|キログラム|キロ|グラム|トン)"
DIMENSION_AMOUNT = rf"{JA_NUMBER}(?:\.[0-9]+)?{MEASURE_UNIT}"


LEXICAL_COMPOUND_HEAD = (
    r"(?:倒(?:す|し|さ)|込(?:む|み|ま|ん)|叫(?:ぶ|び|ば|ん)|合(?:う|い|わ|っ)"
    r"|据え|回(?:す|し|さ)|付け|替え|散ら(?:す|し|さ))"
)

SPEAKER_REFERRING = r"(?:私|わたし|僕|ぼく|俺|おれ)"
TOWARD_SPEAKER = r"(?:くれ|下さ|くださ)(?:た|る|っ[たて]|い|り)"
AWAY_FROM_SPEAKER = r"(?:や(?:る|った|って|ります)|あげ(?:る|た|て|ます))"
GIFT_PREDICATE = r"(?:[一-龯ァ-ヿー]{1,12}を|[一-龯][ぁ-ん]{0,6}(?:[いきしちみりっん]て|[いん]で))"


INVOLUNTARY_CAUSATIVE = (
    r"(?:気絶|卒倒|失神|落胆|失望)させ"
    r"|(?:死な|驚か|笑わ)せ"
)
CAUSATIVE_NOMINAL = r"(?:[一-龯ァ-ヿー]{1,10}|僕|私|彼|君)"


BOARDING_NOMINAL = r"(?:バス|電車|車|飛行機|船|列車|自転車|タクシー|地下鉄)"
ANIMATE_ACTOR = stem_pattern(
    tuple(word for word, kind in JA_HEADS.items() if overlaps(kind, PERSON | Nominal.ANIMAL))
    + ("僕", "私")
)

FINITE_CLAUSE_END = r"(?:[一-龯][ぁ-ん]{0,6}(?:[るうくぐすつぬぶむた]|ない)|(?:した|する|しない))"
CONTENT_GOVERNOR = r"(?:言|思|考|決|聞|尋|教|知|覚|確か|調べ|伝|説明|頼)"
CONTINUATIVE_BEFORE_CLAUSE_NOUN = r"(?:泳ぎ|帰り|来り|走り|読み|飲み|書き|話し|待ち)"
ADNOMINAL_PAST = (
    r"(?:(?:読|飲|編|頼)んだ|(?:書|描|磨)いた|(?:買|洗|使|切|取)った|"
    r"(?:起き|食べ|開け|閉め|借り)た)"
)


TIME_NOUN = r"(?:時|朝|昼|夕方|夜|午前|午後|晩|月|年|春|夏|秋|冬|曜日|翌日|週末|時刻|期限)"
RESULT_OBLIQUE = r"(?:山|木|岩|森|星|雲|音|声|人|動物|顔|景色|光)"
SURFACE_SUPPORT = r"(?:椅子|イス|ベンチ|席|台|床|ソファ|枝|縁|段|岩|板)"
EXISTENTIAL_ACTIVITY = r"(?:会議|式|授業|事故|地震|行事|催し|祭り)"
STUDIED_CONTENT = r"(?:言葉|日本語|英語|数学|漢字|歴史|物理|単語|文法|発音|答え|方法|宿題|歌|答)"
RECIPIENT_TRANSFER = (
    r"(?:渡(?:す|した|さない)|届け(?:る|た|ない)|送(?:る|った|らない)|返(?:す|した|さない))"
)


GODAN_PAST_BASES = {
    "った": "会買洗使拾走帰待入取切座立降売言思追渡",
    "いた": "書描歩磨拭聴聞引咲開働",
    "いだ": "急泳注騒漕稼",
    "した": "返貸押消出渡話直帰",
    "んだ": "読飲頼運住死飛遊",
}
ICHIDAN_PAST_BASES = (
    "開け",
    "閉め",
    "見",
    "食べ",
    "入れ",
    "教え",
    "借り",
    "捨て",
    "植え",
    "起き",
    "寝",
    "出",
)
PAST_INFLECTION_EDGE = r"(?=$|[、。！？一-龯ァ-ヿ]|よ|ね|か|ら|り|の|ので|けれど|です)"
WRONG_PAST_ALLOMORPH = re.compile(
    rf"{BEFORE_PROPERTY}(?:"
    + "|".join(
        stem
        + stem_pattern(
            tuple(ending for ending, stems in GODAN_PAST_BASES.items() if stem not in stems)
        )
        for stem in sorted(set("".join(GODAN_PAST_BASES.values())))
    )
    + rf"|{stem_pattern(ICHIDAN_PAST_BASES)}(?:った|いた|いだ|んだ)"
    + rf"|[急泳注騒漕稼]いった){PAST_INFLECTION_EDGE}"
)
NEGATIVE_END_COLLISION = re.compile(
    rf"{BEFORE_PROPERTY}(?:[会買洗使]い|[歩書聞咲]き|[読飲頼]み|[急泳]ぎ|[帰走入]り)"
    r"(?:ない|なかった)(?=$|[、。！？一-龯ァ-ヿよねか]|ので|のに)"
    r"|(?:ないた|れるなかっ)(?=$|[た、。！？一-龯ァ-ヿよねか]|ら|り)"
)

VOICE_CLOSURE = re.compile(
    r"(?:(?:させ|[かがたなばまらわ]せ)され"
    r"|(?:[っいし]た|[いん]だ)(?:られ|させ)"
    r"|(?:組み立て|片付け|開け|閉め|植え|飲ませ|食べさせ)る(?:られ|させ))"
    r"(?:る|た|て|たい|ない|ます|ました)"
    r"|(?:られ|され)でし(?:た|ょう)"
    r"|(?:られ|され)て(?:です|たる)(?=$|[、。！？])"
)
DERIVED_PREDICATE_FORM = re.compile(
    r"(?:したい|てたい|でたい|られたい|させたい)(?:しま|終え|始め)"
    r"|(?:し|見|寝|開け|閉め|食べ)いて(?=$|[、。！？一-龯ァ-ヿ])"
    r"|(?:走|帰|切|転)りせ(?:る|た|て|たい|ない|ます|ました)"
)

CLAUSE_CONSTRAINTS = {
    "WISH_CONTROLLER_ROLE": re.compile(
        rf"{ANIMATE_ACTOR}へ(?:は|も)?(?:[一-龯ァ-ヿー]{{1,11}}を)?"
        r"(?:食べ|飲んで|読んで|見|聞い|歩い|座っ|休んで)(?:て)?"
        r"(?:ほし|欲し)(?:い|かった|くない)" + CASE_SELECTION_EDGE
    ),
    "CLEFT_CASE_BEFORE_COPULA": re.compile(
        r"のは[^、。！？]{1,20}を(?:ですか|なのですか|である)(?=$|[、。！？])"
    ),
    "FOCUS_BEFORE_CORE_CASE": re.compile(
        rf"(?:{JA_NUMBER}人(?:でも|も)|(?:誰|だれ|何|なに)(?:に)?も|しか)を"
        r"(?=[一-龯ァ-ヿーぁ-ん])"
        r"|だけも(?=[一-龯ァ-ヿー][ぁ-ん]{0,5}(?:[らせ]れる|[らせ]れた|られる))"
    ),
    "BENEFACTIVE_OBJECT_ROLE": re.compile(
        rf"{ANIMATE_ACTOR}を[おご]?[一-龯ァ-ヿー]{{1,15}}を(?:{TRANSITIVE_CONVERB})"
        rf"(?:{CONTROL_AUXILIARY})"
    ),
    "POTENTIAL_VOICE_SELECTION": re.compile(
        rf"(?:{ANIMATE_ACTOR}を(?:入|走|帰)り(?:やす|にく)(?:い|くな|かっ)"
        r"|[一-龯ァ-ヿー]をできさせ(?:る|た|て|ない|ます|ました))"
    ),
    "DISTRIBUTION_RESTRICTOR_ORDER": re.compile(
        rf"(?:(?:その|この|あの){JA_NUMBER}[{JA_COUNTER}つ個]ずつの|"
        rf"{JA_NUMBER}[{JA_COUNTER}つ個]ずつの(?:その|この|あの))(?=[一-龯ァ-ヿー])"
    ),
    "NOMINAL_COORDINATION_GOVERNS_NOMINALS": re.compile(
        rf"[一-龯ァ-ヿー]が[一-龯ァ-ヿー]{{1,12}}を{JA_NUMBER}[{JA_COUNTER}つ個]と"
        rf"(?:[一-龯ァ-ヿー]{{1,14}}が){{1,2}}[一-龯ァ-ヿー]{{1,12}}を{JA_NUMBER}[{JA_COUNTER}つ個]"
    ),
    "PREDICATIVE_EVENT_CASE": re.compile(
        rf"{ANIMATE_ACTOR}は[^、。！？]{{0,35}}(?:[っいし]た|[いん]だ|食べた|見た)ことに"
        r"(?:ある|あります)(?=$|[、。！？])"
    ),
    "RESUMPTIVE_THEME_IN_RELATIVE": re.compile(
        rf"(?:{ANIMATE_ACTOR}|[ァ-ヿー]{{2,8}})が(?:それ|これ|あれ)(?:ら)?を"
        r"(?:食べた|飲んだ|買った|読んだ)ことが(?:明らか|明白|確か)な"
        r"(?:芋|野菜|パン|果物|牛乳|魚|肉|本|雑誌|新聞)"
    ),
    "WRONG_PAST_ALLOMORPH": WRONG_PAST_ALLOMORPH,
    "NEGATIVE_END_COLLISION": NEGATIVE_END_COLLISION,
    "VOICE_CLOSURE": VOICE_CLOSURE,
    "DERIVED_PREDICATE_FORM": DERIVED_PREDICATE_FORM,
    "TEMPORAL_ALIGNMENT": re.compile(
        rf"{TIME_NOUN}へ(?=[^、。！？]{{0,11}}(?:結婚|開会|始ま|終わ|営業|出勤|会(?:った|う)))"
    ),
    "ARGUMENT_OF_POSITION": re.compile(
        rf"{SURFACE_SUPPORT}を(?:座(?:る|った|らない)|立(?:つ|った|たない))" + CASE_SELECTION_EDGE
    ),
    "PERCEIVED_AS": re.compile(
        rf"{RESULT_OBLIQUE}へ(?:見え(?:る|た|ない)|聞こえ(?:る|た|ない)|似(?:る|た|ている))"
        + CASE_SELECTION_EDGE
    ),
    "EVENT_AT_LOCATION": re.compile(
        rf"{LOCATIVE_NOUN}へ{EXISTENTIAL_ACTIVITY}が(?:ある|あった|ない|起きた|始まった)"
        + CASE_SELECTION_EDGE
    ),
    "CONTENT_ARGUMENT_CASE": re.compile(
        rf"{STUDIED_CONTENT}に(?:勉強し(?:た|ます|ない)|学(?:ぶ|んだ|ばない)|教え(?:た|る|ない)|習(?:う|った|わない))"
        + CASE_SELECTION_EDGE
    ),
    "PARTNER_ARGUMENT_CASE": re.compile(
        rf"{ANIMATE_ACTOR}に(?:結婚|恋愛)し(?:た|ている|ます|ない)" + CASE_SELECTION_EDGE
    ),
    "RECIPIENT_ARGUMENT_CASE": re.compile(
        rf"{ANIMATE_ACTOR}を[^、。！？]{{1,12}}を{RECIPIENT_TRANSFER}"
        rf"|{ANIMATE_ACTOR}に(?:{ANIMATE_ACTOR})に[^、。！？]{{0,14}}を{RECIPIENT_TRANSFER}"
    ),
    "EVENTIVE_ACTOR_CASE": re.compile(
        r"を(?:すぐ|たちまち|急に)?(?:咲いた|咲く|咲かない|音が?した)" + CASE_SELECTION_EDGE
    ),
    "CONTENT_JUNCTION": re.compile(
        rf"{FINITE_CLAUSE_END}を(?=(?:と)?{CONTENT_GOVERNOR})"
        rf"|{FINITE_CLAUSE_END}で(?=(?:伝え|説明し|尋ね|聞(?:く|いた|き|か)))"
        r"|かで(?=(?:説明し|確かめ|尋ね|聞(?:く|いた|き|か)))"
        r"|かが(?=聞(?:く|いた|かなかった|かない|きます))"
        rf"|かどう[をが](?={CONTENT_GOVERNOR})"
    ),
    "CAUSAL_JUNCTION": re.compile(
        rf"{FINITE_CLAUSE_END}(?:から|ので|のに)[がをへ](?=[、。！？一-龯ァ-ヿ])"
    ),
    "CLAUSE_NOUN_JUNCTION": re.compile(
        rf"{CONTINUATIVE_BEFORE_CLAUSE_NOUN}(?:のを|こと[をがはに])"
        r"|[一-龯][ぁ-ん]{0,5}[かがさざたなばまらわ]なく(?:のを|こと[をがはに])"
    ),
    "ADNOMINAL_JUNCTION": re.compile(rf"{ADNOMINAL_PAST}の(?=[一-龯ァ-ヿー]{{1,14}}[がをはに])"),
    "EVENT_ARGUMENT_MARKING": re.compile(
        rf"{FINITE_CLAUSE_END}は(?:{I_STEM}い|{NA_STEM}だ|困難だ|可能だ|不可能だ)"
        rf"{CASE_SELECTION_EDGE}"
    ),
    "ANIMATE_MOTION": re.compile(
        rf"{ANIMATE_ACTOR}を(?:眠(?:った|る|らない|りました)|寝(?:た|る|ていた|ない)"
        r"|歩(?:いた|く|かない)|走(?:った|る|らない)|入(?:った|る|らない))" + CASE_SELECTION_EDGE
    ),
    "ANIMATE_EXISTENTIAL": re.compile(
        rf"{ANIMATE_ACTOR}を(?:い|居)(?:る|た|ない|なかった|ます|ました)" + CASE_SELECTION_EDGE
    ),
    "BOARDING_ROLE": re.compile(
        rf"{BOARDING_NOMINAL}を(?:乗(?:った|る|らない|ります)|乗り込(?:んだ|む))"
        + CASE_SELECTION_EDGE
    ),
    "GOAL_LOCUS": re.compile(
        rf"(?:{ARRIVAL_GOAL}|廊下|通路|庭|部屋|家|村|町|東京|大阪|京都)を"
        r"(?:入(?:った|る|らない|ります)|来(?:た|る|ない|ました))" + CASE_SELECTION_EDGE
    ),
    "CAUSATIVE_SECOND_ACTOR": re.compile(
        rf"{CAUSATIVE_NOMINAL}が{CAUSATIVE_NOMINAL}[にを]{CAUSATIVE_NOMINAL}が(?![らりるれろっ])"
        r"[^、。！？]{0,18}?(?:させ|[かがたなばまらわ]せ)(?:る|た|て|たい|ない|ます|ました)"
    ),
    "CAUSATIVE_OBLIQUE_CAPACITY": re.compile(
        rf"{CAUSATIVE_NOMINAL}に(?:[一二三四五六七八九十0-9]+人)?{CAUSATIVE_NOMINAL}に"
        rf"(?:(?:[一-龯ァ-ヿー]{{1,11}}を)?(?:吸わ|会わ)せ|{ARRIVAL_GOAL}に出頭させ)"
        r"(?:る|た|て|たい|ない|ます|ました)"
    ),
    "CAUSATIVE_FORM_SELECTION": re.compile(
        r"(?:てみる|[さ]せる)さ?(?:せ|られ)(?:る|た|て|たい|ない|ます|ました)"
        r"|(?:焼き|走り|転び)させ(?:る|た|て|たい|ない|ます|ました)"
        r"|(?:[一-龯ァ-ヿー]+を)見えさせ(?:る|た|て|たい|ない|ます|ました)"
    ),
    "INTRANSITIVE_CAUSEE_CASE": re.compile(
        rf"(?:[一-龯ァ-ヿー]{{1,12}}|僕|私)に(?:突然|急に|無理に|無理やり|思わず)?"
        rf"(?:{INVOLUNTARY_CAUSATIVE})(?:る|た|て|たい|よう|ない|ます|ました){CASE_SELECTION_EDGE}"
    ),
    "COMPOUND_BOUNDARY": re.compile(
        rf"(?:そうし|お[一-龯][ぁ-ん]{{0,5}}になり){LEXICAL_COMPOUND_HEAD}"
        r"|[一-龯][ぁ-ん]{0,5}[るうくぐすつぬぶむ](?:続け|始め|終え|損ね|忘れ)[ぁ-ん]"
    ),
    "BENEFACTIVE_DIRECTION": re.compile(
        rf"{SPEAKER_REFERRING}[がは][^、。！？が]{{0,14}}?{GIFT_PREDICATE}{TOWARD_SPEAKER}"
        rf"|{SPEAKER_REFERRING}を[一-龯][ぁ-ん]{{0,6}}(?:[いきしちみりっん]て|[いん]で)"
        rf"{AWAY_FROM_SPEAKER}"
    ),
    "MEASURE_PREDICATION": re.compile(
        rf"(?:{DIMENSION_AMOUNT}(?:の)?{DIMENSION_NOMINAL}|{DIMENSION_NOMINAL})(?:ある|あります)"
        rf"|(?:の{DIMENSION_NOMINAL}|軽さ){DIMENSION_AMOUNT}(?:で)?(?:ある|あります)"
        rf"|{DIMENSION_NOMINAL}がで(?:ある|あります)"
        rf"|より{DIMENSION_NOMINAL}{DIMENSION_AMOUNT}(?:で)?(?:ある|あります)"
    ),
    "ADNOMINAL_DEGREE": re.compile(
        rf"(?:{NA_STEM}|可能|困難|容易|不可能|明らか|明白)(?:だ(?=[一-龯ァ-ヿー])|[だな](?=より)|な(?=と(?:思|考)))"
    ),
    "EVIDENTIAL_SELECTION": re.compile(
        r"(?:です|ます|でした|ました)そう"
        r"|(?:だろう|でしょう|ですか)らし(?:い|かっ)"
        rf"|{NOMINAL_EVIDENTIAL_INPUT}そう(?:だ|です|[。！？、]|$)"
        r"|お[一-龯][ぁ-ん]{0,4}そう(?:だ|です|[。！？、]|$)"
        r"|そう(?:な(?:だ|で|と(?=[言話思考])|[。！？、]|$)|にら|だ(?=[一-龯ァ-ヿー]))"
        rf"|{BEFORE_PROPERTY}{HEARSAY_CLAUSE}そうな(?=[一-龯ァ-ヿー])"
    ),
    "NEGATIVE_MANNER": re.compile(
        r"[一-龯][ぁ-ん]{0,7}(?<!く)"
        + NEGATIVE_INFINITIVE_EDGE
        + r"|[一-龯][ぁ-ん]{0,7}[かがさたなばまらわ]なくて"
        r"[^、。！？]{0,18}(?:見|食べ|買い|遊び)に(?:行|来)"
        + r"|(?:[赤青白黒]|寒|暑|眠|熱|短|長|重|軽|辛|甘)くないで[、。]"
    ),
    "SHARED_SUBJECT_CONVERB": re.compile(
        r"[一-龯][ぁ-ん]{0,7}(?:[いきぎしちにびみり]|寝|見|食べ)ながら[、,]?"
        r"(?:(?:父|母|姉|妹|弟|兄|私|僕|子ども|子供|[ァ-ヿー]{2,8})は|(?:太郎|花子)が)"
        r"|[一-龯ァ-ヿー]だながら|が自分が[一-龯][ぁ-ん]{0,7}ながら"
    ),
    "TEMPORAL_ADJUNCT": re.compile(
        r"[一-龯][ぁ-ん]{0,7}(?:(?:[っいし]た|[んい]だ)までに"
        r"|[るうくぐすつぬぶむ]の前に)"
    ),
    "OBSERVED_DESIRE_THEME": re.compile(
        rf"{DESIRED_NOMINAL}が(?:よく|もっと|とても)?"
        r"(?:(?:見|読み|聞き|飲み|食べ|買い|習い|作り|使い|着|履き)た|(?:ほ|欲)し)"
        r"が(?:る|っ[たて]|り|ら)"
    ),
    "READABLE_THEME": re.compile(
        r"(?:本|新聞|手紙|雑誌|漢字|文章|資料|文字|名前|説明|英語|日本語|"
        r"(?:机|台|棚)の上|もっと|とても|かなり)に読み(?:やす|にく)"
        r"(?:い|くな|かっ)"
    ),
    "OBLIQUE_STIMULUS": re.compile(
        r"[一-龯ァ-ヿー]を(?:すごく|とても|少し)?(?:うんざり|退屈|びっくり|がっかり)"
        r"し(?:た|て|ない|ます|ました)"
    ),
    "BARE_CLAUSE_CASE": re.compile(
        r"[一-龯][ぁ-ん]{0,7}(?:(?<![かがば])た|[んい]だ)を(?=[一-龯ァ-ヿー]|でき|ください)"
    ),
    "GENITIVE_THEME": re.compile(
        r"(?:ゴミ|ごみ|音楽|羽目|座布団|卵|足|力|芋|本|手紙)の"
        r"(?:捨て[るた]|運び込(?:む|んだ)|好[むん]|外[すし]|洗(?:う|った)|入れ[るた]|温め[るた]|食べ[るた])"
    ),
    "CAUSATIVE_THEME_CASE": re.compile(
        r"(?:語|意味|理屈|道理|事実|気持ち|状況)が(?:分|わ)からせ(?:る|た|て|よう|たい)"
        r"|(?:目|眼)が(?:瞑|つぶ)らせ(?:る|た|て|よう|たい)"
        r"|(?:花|木|草|野菜|苗|種)が(?:植え|ま[かき])させ(?:る|た|て|られ)"
        r"|(?:果物|野菜|食材|魚|肉)に(?:腐|いた)らせ(?:る|た|て)"
    ),
    "CONTROLLED_THEME_CASE": re.compile(
        r"に(?:は|も)?(?:[一-龯ァ-ヿー]{1,12}の)?[一-龯ァ-ヿー][一-龯ァ-ヿーぁ-ん]{0,16}が"
        rf"(?:すぐ|ちゃんと|早く|きちんと)?(?:{TRANSITIVE_CONVERB})(?:は|も)?{CONTROL_AUXILIARY}"
    ),
    "NEGATIVE_CONTROL_CONVERB": re.compile(
        rf"[一-龯][ぁ-ん]{{0,9}}なくて(?:{CONTROL_AUXILIARY}|い[るた])"
    ),
    "GOAL_USE": re.compile(
        rf"{ARRIVAL_GOAL}[でとを](?:着(?:いた|く|かない|きます)|到着し(?:た|て|ない|ます))"
        + CASE_SELECTION_EDGE
    ),
    "PATH_USE": re.compile(
        rf"(?:{ROUTE}に|(?:{ROUTE}|{ROUTE_PLACE})が){ROUTE_VERB}(?:{CASE_SELECTION_EDGE}|(?<=て))"
        r"|(?:町|公園|道|道路|通り)に(?:散歩し|歩き回っ)(?:た|ます|ている|ない)"
    ),
    "STATIC_LOCUS": re.compile(
        rf"{LOCATIVE_NOUN}[でがへ][^、。！？]{{0,12}}?"
        r"(?:本|客|椅子|地図|子供|子ども|公園|住宅地)が(?:あった|ある|いた|いる)"
        + CASE_SELECTION_EDGE
    ),
    "RESULT_LOCUS": re.compile(
        r"(?:壁|板|黒板|窓|表紙|地面)で(?:[一-龯ァ-ヿー]{1,12}の)?"
        r"(?:名前|文字|絵|矢印|数字)が(?:[一-龯ァ-ヿー]{1,5}で)?"
        r"(?:書いて|描いて|刻んで|彫って|付けて)あ(?:る|った|ります)"
    ),
    "RESULT_ADJECTIVE": re.compile(rf"{NA_STEM}で(?:して(?:くれ|ください)|し(?:た|ます|たい))"),
    "STATIVE_CASE": re.compile(
        r"を(?:ほ|欲)し(?:い|かった|くな(?:い|った|る))(?=$|[、。！？]|[よねか]$|ので|から)"
        r"|を(?:分|わ)か(?:る|った|らな(?:い|かった)|りやすい)(?=$|[、。！？]|[よねか]$|ので|から)"
        r"|に(?:好き|嫌い|(?:上手|下手|得意|苦手))(?:だ|だった|で(?:す|した)|な(?:こと|の))(?=$|[、。！？]|[よねか]$|ので|から)"
        r"|(?:[ァ-ヿー]{2,10}|私|僕|誰|先生|父|母)に[一-龯ァ-ヿー]{1,12}が(?:好き|嫌い|得意|苦手|上手|下手)(?:だ|だった|で(?:す|した))(?=$|[、。！？]|[よねか]$|ので|から)"
        r"|(?:[ァ-ヿー]{2,10}|私|僕|父|母)に[一-龯ァ-ヿー]{1,12}が(?:好き|嫌い|得意|苦手|上手|下手)なこと[がはを][一-龯ァ-ヿーぁ-ん]{1,8}が知"
        r"|(?:漢字|意味|本|数学|英語|日本語|理由|気持ち)に(?:分|わ)か(?:る|った|らな(?:い|かった))(?=$|[、。！？]|[よねか]$|ので|から)"
        r"|(?:[るうくぐすつぬぶむた]|ない)ことがし(?:た(?!い)|ます|ました|てほし)"
    ),
    "PURPOSE_MORPHOLOGY": re.compile(
        r"(?:[一-龯][ぁ-ん]{0,3}[いきぎしちにびみり]ために|なくように|"
        r"(?<!こ)[一-龯][ぁ-ん]{0,3}[るうくぐすつぬぶむ]ため[がをへ])"
    ),
    "TEMPORAL_MORPHOLOGY": re.compile(
        r"(?:[一-龯][ぁ-ん]{0,4}(?:[っいし]た|んだ|いだ)前に"
        r"|[一-龯][ぁ-ん]{0,3}[るくぐすつぬぶむう]後(?:で|に)|"
        r"(?:[一-龯][ぁ-ん]{0,3}[るくぐすつぬぶむう])ば(?=[、。]|[一-龯ァ-ヿ]))"
    ),
    "CONDITIONAL_MORPHOLOGY": re.compile(
        r"(?:[一-龯][ぁ-ん]{0,2}[りきぎみびし]と、"
        r"|(?:高|安|寒|暑|眠|細|太|白|深|早|遅|暗|明る|重|軽)いても"
        r"|[一-龯][ぁ-ん]{0,5}(?:ている|でいる)ても)"
    ),
    "ADJACENT_CASES": re.compile(
        r"がが|にに(?!おい|や|ぎ)|[がを]は(?=[一-龯ァ-ヿ、。]|$)|をの(?=[一-龯ァ-ヿ、。]|$)"
        r"|(?<![ますい])でに|(?:に|で)へ|(?<![こひ])とへ"
        r"|(?:に|へ|と|は)から|から(?:[にをへ]|まで)(?=[一-龯ァ-ヿ、。]|$)"
        r"|(?:[るた]|ない|[」』])とと(?!も)"
    ),
    "BAD_NOMINAL_LINK": re.compile(
        r"[をが]しか(?=[一-龯ァ-ヿ])"
        r"|(?:のに|ので|ために)(?:だ|です)(?=[、。！？]|$)"
        r"|(?:の[にへ][上下前後]|(?:駅|学校|部屋|机|家)なの近く)"
    ),
    "RELATIVE_GOVERNOR": re.compile(
        r"(?:と思う|と考える|という|書く|読む|買う|見つける|開ける|閉める|作る|つくる|取る|運ぶ)"
        r"(?:た|ない)(?=$|[一-龯ァ-ヿー、。！？])"
    ),
    "SUBORDINATE_ATTACHMENT": re.compile(
        r"(?:[ぬむぶるうくぐつす]|ない)はいた(?=$|[。！？、])"
        r"|(?:[一-龯][ぁ-ん]{0,2}た)て(?=$|[。！？、]|[一-龯ァ-ヿ])"
        r"|(?:(?:かっ|なく|眠く|暗く|静かに|暑く|寒く|狭く|広く)の(?=[一-龯ァ-ヿ]))"
    ),
    "BARE_BEFORE_PAST": re.compile(
        r"[一-龯][ぁ-ん]{0,3}[るうくぐすつぬぶむ]た(?=$|[よねか。！？一-龯ァ-ヿ]|ら|い)"
    ),
    "COPULA_ATTACHMENT": re.compile(r"だで|(?<![いん])だので|(?:です|ます)だ(?:ので|から)"),
    "CASE_COLLISION": re.compile(
        r"[がをへ][をへ]|[をへにで]が|[にで]を|[をへ]に"
        r"|にへ|(?<!ま)でで(?=[一-龯ァ-ヿ])|(?:[るた]|ない|[」』])とを"
        r"|[」』](?:をと|と[にへ]|に(?=[言話伝教聞答]))"
    ),
    "CASE_BOUNDARY_COLLISION": re.compile(r"(?:がに|をで)(?=[一-龯ァ-ヿ、]|ください|$)"),
    "DOUBLE_OBJECT": re.compile(r"のを[一-龯ァ-ヿー]+を[^てで、。]*$"),
    "CONVERB_CASE": re.compile(r"[いきぎしちにびみりっん]て[がをへ]"),
    "POLITE_COLLISION": re.compile(
        r"(?:ました|ください)(?:た|ます)|(?:ます|です)た"
        r"|(?:です|ました|ます)を(?:か|だ|$)"
        r"|(?:[るうくぐつぬぶむ]|(?<!ま)す)ま(?:す|した|せん)"
    ),
    "AUXILIARY_ATTACHMENT": re.compile(
        r"(?:[一-龯][ぁ-ん]{0,3}[るぐつむぬぶうす]|[一-龯]く)"
        r"(?:て(?=い[るた]|から|お[くい]|しま[うっ]|み[るた]|ください)|ながら|しまった|おいた|みた)"
        r"|(?:られ|させ)たない|たい(?:ます|ました)"
    ),
    "CONTINUATIVE_SELECTION": re.compile(
        r"お(?![生産]まれ)[一-龯][ぁ-ん]{0,4}(?:[るうくぐすつむぬぶ]|[っいしきぎちびみりん]て|[いん]で|[かがさざたなばまらわ]れ)にな(?:る|っ|り|ら)"
        r"|お[一-龯][ぁ-ん]{0,4}に(?:ありませ|ありました|したでした)"
        r"|[一-龯][ぁ-ん]{0,4}[るうくぐすつむぬぶ](?:たく(?:ない|なかった)|やす(?:い|かった)|にく(?:い|かった)|える(?=$|[。！？、]))"
        r"|(?:[っいしん]て|[いん]で)(?:やす|にく)(?:い|く|かっ)"
    ),
    "ADJECTIVE_COLLISION": re.compile(r"ないか(?:った|ろ)|いく(?:な[るっり]|す[るりっ]|した)"),
    "PREDICATE_CASE": re.compile(r"の[はが][^、。]+[がを](?:だ|だった|です|でした)(?:よ|ね)?$"),
}
NOMINAL_FRAGMENT = re.compile(
    rf"(?:[るうくぐすつぬぶむた]|ない|{I_STEM}い)[一-龯ァ-ヿ][一-龯ァ-ヿー]*$"
)
QUESTION_NOMINAL_FRAGMENT = re.compile(r"(?:かどうか|か[^、。！？]{3,28}か)の[一-龯ァ-ヿー]+$")
REDUNDANT_NOMINALIZER = re.compile(r"[るうくぐすつぬぶむ]のことができ")


def licenses_utterance(text: str, interrogative: bool) -> bool:
    return bool(
        ASSERTION_END.search(text)
        or (
            CLAUSAL_MOOD.search(text)
            and not text.endswith(("のの", "がの", "ての", "での", "そうの"))
        )
        or IMPERATIVE_END.search(text)
        or NOMINAL_FRAGMENT.search(text)
        or QUESTION_NOMINAL_FRAGMENT.search(text)
        or (
            interrogative
            and QUESTION_CUE.search(text)
            and not text.endswith(tuple("がをへにでとの"))
        )
    )


class Japanese:
    def __init__(self, disabled: str = "") -> None:
        self.disabled = disabled

    def accepts(self, sentence: str) -> bool:
        text = japanese_clause_text(sentence)
        interrogative = sentence.rstrip().endswith(("?", "？"))
        cleft = None if self.disabled == Construction.CLEFT else licenses_clefts(text)
        if BAD_ADJECTIVAL_NOMINALIZATION.search(text):
            return False
        if text.endswith("な") and text[:-1].endswith(NA_LEXEMES):
            return False
        return (
            licenses_property(text)
            and licenses_classifier(text)
            and (self.disabled == Construction.RESULTATIVE or licenses_resultatives(text))
            and cleft is not False
            and not REDUNDANT_NOMINALIZER.search(text)
            and licenses_utterance(text, interrogative)
            and not any(
                rule.search(text)
                for name, rule in CLAUSE_CONSTRAINTS.items()
                if cleft is not True or name not in {"PREDICATE_CASE", "CLEFT_CASE_BEFORE_COPULA"}
            )
        )
