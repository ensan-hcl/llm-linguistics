import re
from collections import Counter
from enum import StrEnum
from typing import NamedTuple

from .english_lexicon import inflection_stems
from .text import is_japanese


class Role(StrEnum):
    SUBJECT = "subject"
    OBJECT = "object"
    OBLIQUE = "oblique"
    GOAL = "goal"
    PATH = "path"


class Frame(NamedTuple):
    required: tuple[Role, ...] = ()
    capacities: tuple[tuple[Role, int], ...] = ()

    def licenses(self, arguments: list[Role]) -> bool:
        realized = Counter(arguments)
        return all(realized[role] for role in self.required) and all(
            realized[role] <= capacity for role, capacity in self.capacities
        )


DEFAULT = Frame(capacities=((Role.OBJECT, 1), (Role.GOAL, 1)))
TRANSITIVE = Frame(required=(Role.OBJECT,))
INTRANSITIVE = Frame(capacities=((Role.OBJECT, 0),))
PREPOSITIONAL = Frame(required=(Role.OBLIQUE,), capacities=((Role.OBJECT, 0),))
JA_OBJECTS = re.compile(r"を(?P<next>[一-龯ァ-ヿーの]{1,27})を")
JA_GOALS = re.compile(r"へ(?P<next>[一-龯ァ-ヿーの]{1,22})へ")
JA_MOTION = re.compile(r"(?:歩|走|通|渡|移|出|入|行|帰|越)[ぁ-ん]{1,10}(?:[。！？]|$)")
JA_ROUTE_HEAD = re.compile(r"(?:道|坂|山|公園|門|橋|川|空|通り|入口|廊下)$")
JA_CAUSATIVE = re.compile(r"せ(?:る|た|て|たい|ない|なかった|ます|ました)(?:[。！？]|$)")
JA_CASE_BOUNDARY = re.compile(
    r"[、。！？]"
    r"|(?:(?<=[たるうくぐつむぬす])|(?<=ない))"
    r"(?:まで|ため|から|ので|のに|こと(?:を|は|が(?!でき))|かどうか|と(?=[言思聞話決]))"
    r"|(?:(?<=[っいしん]て)|(?<=[いん]で))(?:から|も|は)"
)
JA_NOMINAL = re.compile(r"[一-龯ァ-ヿー]{1,11}(?:[いきぎしりみ]{1,2})?$")
JA_BODY_PART = re.compile(r"(?:指|目|髪|腕|足|頭|歯|手|背中|耳|肩|首)$")
JA_PERSON_COUNT = re.compile(r"を(?:約|およそ)?[0-9０-９一二三四五六七八九十百千数]+(?:人|名)")
EN_PREDICATES = {
    **dict.fromkeys(
        (
            "admire",
            "appreciate",
            "approach",
            "ascertain",
            "astonish",
            "boycott",
            "conceal",
            "describe",
            "desert",
            "devour",
            "diagnose",
            "discover",
            "discuss",
            "disgust",
            "dislike",
            "distract",
            "embarrass",
            "examine",
            "fell",
            "find",
            "greet",
            "haunt",
            "impress",
            "inspect",
            "insult",
            "involve",
            "like",
            "mention",
            "notice",
            "recognize",
            "reference",
            "research",
            "resemble",
            "respect",
            "reveal",
            "stun",
            "tell",
        ),
        TRANSITIVE,
    ),
    **dict.fromkeys(
        (
            "arrive",
            "concur",
            "disappear",
            "appear",
            "occur",
            "vanish",
            "die",
            "happen",
            "laugh",
            "weep",
            "shrug",
            "sigh",
            "sneeze",
            "blink",
            "yawn",
            "smile",
            "fall",
            "exist",
            "cope",
            "interact",
            "collaborate",
            "grin",
            "chuckle",
            "shiver",
            "swim",
            "cough",
            "depart",
            "react",
            "compete",
            "respond",
            "reply",
        ),
        INTRANSITIVE,
    ),
    **dict.fromkeys(("boast", "disagree", "rely", "depend", "consist", "apologize"), PREPOSITIONAL),
}
PASSIVE_OBLIQUES = {
    "chat": {"with", "to"},
    "clash": {"with"},
    "collaborate": {"with"},
    "compete": {"with", "against"},
    "complain": {"about", "to", "of"},
    "confer": {"with", "on"},
    "conspire": {"with", "against"},
    "disagree": {"with", "about", "on"},
    "grin": {"at"},
    "joke": {"about", "with"},
    "laugh": {"at", "with", "about"},
    "lie": {"to", "about"},
    "reply": {"to"},
    "respond": {"to"},
}
NO_PASSIVE_SUBJECT = frozenset(
    {
        "arrive",
        "blink",
        "concur",
        "cough",
        "depart",
        "die",
        "grin",
        "happen",
        "occur",
        "shiver",
        "sigh",
        "sneeze",
        "struggle",
        "vanish",
        "weep",
        "yawn",
    }
)
IRREGULAR = {
    "found": "find",
    "fell": "fall",
    "fallen": "fall",
    "told": "tell",
    "died": "die",
    "wept": "weep",
    "swam": "swim",
    "swum": "swim",
    "disappeared": "disappear",
    "appearing": "appear",
    "occurring": "occur",
}


def lemma(word: str) -> str:
    if word in IRREGULAR:
        return IRREGULAR[word]
    return next((stem for stem in inflection_stems(word) if stem in EN_PREDICATES), "")


JA_ACCUSATIVE = re.compile(r"[一-龯ァ-ヿー]を(?:[一-龯ァ-ヿー]{1,9}(?:で|に|から))?$")
JA_NOMINATIVE_PAIR = re.compile(
    r"[一-龯ァ-ヿー]{1,14}が(?:[一-龯ァ-ヿー]{1,10}(?:で|に|から))?"
    r"(?P<head>[一-龯ァ-ヿー]{1,12})が$"
)
JA_AFFECTED_HEADS = re.compile(r"(?:顔|目|眼|耳|足|腰|口|首|歯|手|髪|腕|背中|喉|財産)$")
JA_EVENT_READINGS = (
    r"(?:咲[くい]|積も[るっ]|見つか[るっ]|止ま[るっ]|届[くい]"
    r"|壊れ|死[ぬん]|眠[るっ]|起き|寝|会[ういっ]|結婚し)"
)
JA_PERCEPTION_READINGS = r"(?:見え|聞こえ|似(?:る|た|て))"
JA_ACTIVE_ENDINGS = (
    r"(?:る|た|ている|ていた|[たで]いた|ます|ました|ません|ない|なかった)?"
    r"(?:の(?:だ|です))?(?:[よねか]|[。！？])?$"
)
JA_OBJECTLESS_HEAD = re.compile(
    r"(?<![一-龯ァ-ヿー])(?:"
    + JA_EVENT_READINGS
    + "|"
    + JA_PERCEPTION_READINGS
    + ")"
    + JA_ACTIVE_ENDINGS
)
JA_SINGLE_SUBJECT = Frame(capacities=((Role.SUBJECT, 1),))


JA_RESULT_TARGET = re.compile(
    r"(?:手|耳|目|胸|心|身|頭|気)へ(?:する|した|入れ[るた]|留め[るた]|な[るっ]|掛け[るた]|かけ[るた])"
)
JA_TO_ADJECTIVAL_RESULT = re.compile(
    r"を(?:赤|青|白|黒|暗|明る|細|太|長|短|広|狭|熱|冷た|大き|小さ)くな(?:る|った|って)"
)


def licenses_japanese_governor(clause: str) -> bool:
    if JA_RESULT_TARGET.search(clause) or JA_TO_ADJECTIVAL_RESULT.search(clause):
        return False
    predicate = JA_OBJECTLESS_HEAD.search(clause)
    if not predicate:
        return True
    preceding = clause[: predicate.start()]
    if JA_ACCUSATIVE.search(preceding):
        return INTRANSITIVE.licenses([Role.OBJECT])
    subjects = JA_NOMINATIVE_PAIR.search(preceding)
    if (
        subjects
        and not JA_AFFECTED_HEADS.search(subjects["head"])
        and re.match(JA_EVENT_READINGS, predicate[0])
    ):
        return JA_SINGLE_SUBJECT.licenses([Role.SUBJECT, Role.SUBJECT])
    return True


def japanese_frames(text: str) -> bool:
    clauses = JA_CASE_BOUNDARY.split(text)
    for clause in clauses:
        if not licenses_japanese_governor(clause):
            return False
        for hit in JA_OBJECTS.finditer(clause):
            left = JA_NOMINAL.search(clause[: hit.start()])
            if not left:
                continue
            roles = [Role.OBJECT, Role.OBJECT]
            predicate = clause[hit.end() :]
            if (
                not JA_CAUSATIVE.search(predicate)
                and JA_MOTION.search(predicate)
                and (JA_ROUTE_HEAD.search(left[0]) or JA_ROUTE_HEAD.search(hit["next"]))
            ):
                roles[1] = Role.PATH
            if not DEFAULT.licenses(roles):
                return False
        if JA_GOALS.search(clause) and not DEFAULT.licenses([Role.GOAL, Role.GOAL]):
            return False
        for numeral in JA_PERSON_COUNT.finditer(clause):
            if JA_BODY_PART.search(clause[: numeral.start()]):
                return False
    return True


def lexical_argument_projection(word: str, categories: set[str]) -> set[str]:
    forms = {tag[2:] for tag in categories if tag.startswith("V_")}
    if not forms:
        return set()
    frame = EN_PREDICATES.get(lemma(word), DEFAULT)
    if not frame.licenses([Role.OBJECT]) or word in CLEAR_INTRANSITIVE_FORMS:
        projections = {f"OBJECTLESS_{form}" for form in forms}
        if word == "fell" and "BASE" in forms:
            projections.remove("OBJECTLESS_BASE")
            projections.add("TRANSITIVE_BASE")
        return projections
    if Role.OBJECT in frame.required:
        return {f"TRANSITIVE_{form}" for form in forms}
    return {f"ACTIVE_{form}" for form in forms}


PASSIVE_MARKERS = frozenset(marker for markers in PASSIVE_OBLIQUES.values() for marker in markers)


def passive_projection(word: str, categories: set[str]) -> set[str]:
    if word in PASSIVE_MARKERS:
        return {f"PASSIVE_MARKER_{word}"}
    if "V_PART" not in categories:
        return set()
    roots = set(inflection_stems(word))
    blocked = roots & NO_PASSIVE_SUBJECT
    markers = {
        marker for root in roots & PASSIVE_OBLIQUES.keys() for marker in PASSIVE_OBLIQUES[root]
    }
    roles = {f"PASSIVE_PART_{marker}" for marker in markers}
    if not blocked and not markers:
        frame = EN_PREDICATES.get(lemma(word), DEFAULT)
        if frame.licenses([Role.OBJECT]):
            roles.add("PASSIVE_PART")
    return roles


def licenses_frames(text: str) -> bool:
    return not is_japanese(text) or japanese_frames(text)


CLEAR_INTRANSITIVES = frozenset(
    {
        "arrive",
        "blink",
        "cough",
        "depart",
        "die",
        "happen",
        "occur",
        "sleep",
        "sneeze",
        "yawn",
        "vanish",
        "weep",
    }
)
CLEAR_INTRANSITIVE_FORMS = {"slept", "died", "wept"}


OBLIQUE_ONLY_GAPS = {
    "agree",
    "apologize",
    "boast",
    "chat",
    "clash",
    "collaborate",
    "compete",
    "complain",
    "concur",
    "confer",
    "conspire",
    "disagree",
    "exist",
    "go",
    "grin",
    "interact",
    "joke",
    "laugh",
    "lie",
    "listen",
    "look",
    "rely",
    "reply",
    "respond",
    "seem",
    "skate",
    "smile",
    "sneeze",
    "sound",
    "stare",
    "surrender",
    "wait",
    "arrive",
    "depart",
    "bike",
}
ADJUNCT_OBJECT_REQUIRED = {
    "annoy",
    "astound",
    "bore",
    "boycott",
    "conceal",
    "describe",
    "discover",
    "disgust",
    "disturb",
    "distract",
    "find",
    "heal",
    "help",
    "hurt",
    "impress",
    "insult",
    "praise",
    "research",
    "see",
    "shock",
    "startle",
    "stun",
    "take",
}
MOTION_WITH_OBJECT = {"escape", "flee", "run", "turn", "walk"}
IRREGULAR_NO_DIRECT_GAP = {"gone", "went", "lay", "lain"}


def extraction_categories(word: str, tags: set[str]) -> set[str]:
    verb_forms = {tag[2:] for tag in tags if tag.startswith("V_")}
    if not verb_forms:
        return set()
    roots = set(inflection_stems(word))
    frame = EN_PREDICATES.get(lemma(word), DEFAULT)
    allows_direct_gap = (
        word not in CLEAR_INTRANSITIVE_FORMS | IRREGULAR_NO_DIRECT_GAP
        and not roots & (CLEAR_INTRANSITIVES | OBLIQUE_ONLY_GAPS)
        and (frame.licenses([Role.OBJECT]) or "swim" in roots)
    )
    labels = set()
    if allows_direct_gap:
        constrained = roots & MOTION_WITH_OBJECT or word in {"ran", "fled"}
        prefix = "MOTION_GAP" if constrained else "OPEN"
        labels.update(f"{prefix}_{form}" for form in verb_forms)
    if "ING" in verb_forms and not (roots & ADJUNCT_OBJECT_REQUIRED) and frame.licenses([]):
        labels.add("COMPLETE_PROGRESSIVE")
    return labels
