from dataclasses import dataclass
from enum import StrEnum

from .english_lexicon import inflection_stems
from .frames import DEFAULT, INTRANSITIVE, Frame, Role


class Construction(StrEnum):
    RESULTATIVE = "resultative"
    CLEFT = "cleft"
    DEGREE_RESULT = "degree_result"


class Relation(StrEnum):
    CAUSE_BECOME = "cause a theme to enter a state"
    BECOME = "enter a state"
    IDENTIFY = "identify the value of a clause's open argument"


@dataclass(frozen=True)
class Result:
    relation: Relation
    theme: Role
    frame: Frame

    def licenses(self, arguments: list[Role]) -> bool:
        return self.frame.licenses(arguments)


CAUSED_RESULT = Result(Relation.CAUSE_BECOME, Role.OBJECT, DEFAULT)
BECOME_RESULT = Result(Relation.BECOME, Role.SUBJECT, INTRANSITIVE)


@dataclass(frozen=True)
class Focus:
    relation: Relation
    slots: frozenset[Role]

    def licenses(self, slot: Role) -> bool:
        return slot in self.slots


CLEFT_FOCUS = Focus(Relation.IDENTIFY, frozenset({Role.SUBJECT, Role.OBJECT, Role.OBLIQUE}))


@dataclass(frozen=True)
class Endpoints:
    english: str
    japanese_i: str = ""
    japanese_na: str = ""


ENDPOINTS = (
    Endpoints(
        "flat straight smooth round square sharp dull", "丸 鋭", "平ら 滑らか 真っ直ぐ まっすぐ"
    ),
    Endpoints(
        "dry wet clean bare shiny bright glossy ragged threadbare", "汚", "きれい 綺麗 ぼろぼろ"
    ),
    Endpoints("red blue white black green yellow pink gray grey", "赤 青 白 黒", "真っ赤 真っ白"),
    Endpoints("thin thick short long wide narrow deep shallow", "薄 厚 短 長 広 狭 深 浅"),
    Endpoints("soft hard loose tight stiff cold hot warm crisp", "柔らか 柔か 固 硬 冷た 熱 温か"),
    Endpoints("open closed shut empty full quiet silent awake dead free", "明る 暗", "空 静か"),
)
ENGLISH_ENDPOINTS = frozenset(word for domain in ENDPOINTS for word in domain.english.split())
JAPANESE_I_ENDPOINTS = tuple(word for domain in ENDPOINTS for word in domain.japanese_i.split())
JAPANESE_NA_ENDPOINTS = tuple(word for domain in ENDPOINTS for word in domain.japanese_na.split())
LOCATION_ENDPOINTS = {"in", "into", "inside", "on", "onto", "under", "behind", "beside"}
PLACEMENT_ACTIONS = {"insert", "lay", "place", "position", "put", "set", "store", "tuck"}

CONTACT_ACTIONS = {
    "bash",
    "beat",
    "bend",
    "brush",
    "crush",
    "cut",
    "drag",
    "flatten",
    "fold",
    "grind",
    "hammer",
    "kick",
    "knock",
    "paint",
    "plane",
    "polish",
    "pound",
    "press",
    "pull",
    "push",
    "roll",
    "rub",
    "sand",
    "scrape",
    "scrub",
    "shake",
    "smash",
    "squeeze",
    "stretch",
    "sweep",
    "twist",
    "wash",
    "wipe",
    "wring",
}

GRADABLE_STATES = {
    "annoy",
    "bore",
    "confuse",
    "damage",
    "depress",
    "disappoint",
    "embarrass",
    "excite",
    "exhaust",
    "frighten",
    "injure",
    "please",
    "relax",
    "satisfy",
    "scare",
    "shock",
    "stress",
    "surprise",
    "tire",
    "worry",
}


def english_degree_state(word: str, categories: set[str]) -> set[str]:
    if "V_PART" in categories and GRADABLE_STATES.intersection(inflection_stems(word)):
        return {"GRADABLE_STATE"}
    return set()


def english_result_projections(word: str, categories: set[str], *, listed: bool) -> set[str]:
    if word in ENGLISH_ENDPOINTS:
        return {"ENDPOINT"}
    if word in LOCATION_ENDPOINTS:
        return {"LOCATION_ENDPOINT"}
    stems = set(inflection_stems(word))
    if stems & PLACEMENT_ACTIONS:
        return {tag.replace("V_", "PLACE_", 1) for tag in categories if tag.startswith("V_")}
    if stems & CONTACT_ACTIONS:
        return {tag.replace("V_", "CHANGE_", 1) for tag in categories if tag.startswith("V_")}
    if not listed and len(word) > 4 and word.isalpha() and word.endswith("ed"):
        # Regular past/participle morphology supplies a candidate action reading locally.
        return {"CHANGE_PAST", "CHANGE_PART"}
    return set()
