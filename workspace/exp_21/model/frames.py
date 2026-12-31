import re
from collections import Counter
from enum import StrEnum
from typing import NamedTuple

from .english_lexicon import inflection_stems
from .text import is_japanese, japanese_analysis_text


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
JA_PERSON_COUNT = re.compile(r"を(?:約|およそ)?[0-9一二三四五六七八九十百千数]+(?:人|名)")
EN_PREDICATES = {
    **dict.fromkeys(
        (
            "flirt",
            "retaliate",
            "testify",
            "correspond",
            "complain",
            "whisper",
            "shout",
            "scream",
            "yell",
        ),
        INTRANSITIVE,
    ),
    **dict.fromkeys(
        (
            "admire",
            "annoy",
            "amaze",
            "amuse",
            "anger",
            "bore",
            "confuse",
            "delight",
            "disappoint",
            "disturb",
            "excite",
            "frighten",
            "frustrate",
            "interest",
            "irritate",
            "outrage",
            "please",
            "shock",
            "surprise",
            "terrify",
            "unsettle",
            "upset",
            "astound",
            "criticize",
            "exasperate",
            "praise",
            "startle",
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
            "conspire",
            "care",
            "grin",
            "chuckle",
            "struggle",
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
    "care": {"for", "about"},
    "flirt": {"with"},
    "retaliate": {"against"},
    "testify": {"to", "against", "about"},
    "correspond": {"with", "to"},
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
IRREGULAR = {
    "found": "find",
    "fell": "fall",
    "fallen": "fall",
    "told": "tell",
    "wept": "weep",
    "swam": "swim",
    "swum": "swim",
}


JA_ACCUSATIVE = re.compile(r"[一-龯ァ-ヿー]を(?:[一-龯ァ-ヿー]{1,9}(?:で|に|から))?$")
JA_NOMINATIVE_PAIR = re.compile(
    r"[一-龯ァ-ヿー]{1,14}が(?:[一-龯ァ-ヿー]{1,10}(?:で|に|から))?"
    r"(?P<head>[一-龯ァ-ヿー]{1,12})が$"
)
JA_AFFECTED_HEADS = re.compile(r"(?:顔|目|眼|耳|足|腰|口|首|歯|手|髪|腕|背中|喉|財産)$")
JA_EVENT_READINGS = (
    r"(?:咲[くい]|降[るっ]|積も[るっ]|見つか[るっ]|止ま[るっ]|届[くい]"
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


# Overt actors in a simple clause occupy one slot of an event frame.
# Nonfinite, potential and adnominal segments are outside this pattern.
JA_MODIFIER = r"(?:この|その|あの|どの|同じ|[一-龯][ぁ-ん]{0,5}[いな])"
JA_CORE_HEAD = r"(?:[一-龯ァ-ヿー]{1,14}(?:さん|くん|ちゃん|たち)?|子ども|ここ|そこ|あそこ|わたし)"
JA_OVERT_HEAD = rf"{JA_MODIFIER}?{JA_CORE_HEAD}"

JA_SHORT_ADJUNCT = rf"(?:{JA_OVERT_HEAD}(?:に|で|へ|から)|大勢|夕方に|すぐ|急いで|よく)"
JA_OVERT_OBJECT = rf"(?:{JA_OVERT_HEAD}(?:の{JA_OVERT_HEAD})?を)"
JA_OVERT_NOMINATIVE = rf"(?:{JA_OVERT_HEAD}(?:の{JA_OVERT_HEAD})?が)"
JA_SIMPLE_EVENT = (
    r"(?:読(?:む|んだ|まなかった|んでい[るた])|使(?:う|った|わない|わなかった)"
    r"|斬(?:る|った)|切(?:る|った|らない|らなかった)|運(?:ぶ|んだ|ばない)|届(?:ける|けた|けない)"
    r"|叱(?:る|った|らない|られた)|愛し(?:てい[るた]|た)|聴(?:く|いた)|見る|見た"
    r"|開(?:く|いた|かない|かぬ)|歩(?:く|いた|かない|いてい[るた])|走(?:る|った|ってい[るた])"
    r"|行(?:く|った|かない|かなかった)|来(?:る|た|ない)|立(?:つ|った|ってい[るた])"
    r"|住(?:む|んだ|んでい[るた])|働(?:く|いた|いてい[るた])"
    r"|渡(?:す|した|さない)|送(?:る|った|らない)|返(?:す|した|さない)|拾(?:う|った|わない)"
    r"|勉強し(?:た|ます|ない)|習(?:う|った|わない)|電話し(?:た|てい[るた])"
    r"|会(?:う|った|わない)|結婚し(?:た|てい[るた])|座(?:る|った|らない))"
)
JA_DOUBLE_ACTOR = re.compile(
    rf"{JA_OVERT_HEAD}が(?:{JA_SHORT_ADJUNCT}|{JA_OVERT_OBJECT}){{0,2}}"
    rf"(?P<second>{JA_OVERT_HEAD})が(?:{JA_SHORT_ADJUNCT}|{JA_OVERT_OBJECT}){{0,3}}"
    rf"{JA_SIMPLE_EVENT}(?:[よねか]|[。！？])?$"
)


JA_DOUBLE_OBJECT = re.compile(
    rf"(?P<first>{JA_OVERT_HEAD})を(?:{JA_SHORT_ADJUNCT}|{JA_OVERT_NOMINATIVE}){{0,3}}"
    rf"(?P<second>{JA_OVERT_HEAD})を{JA_SIMPLE_EVENT}(?:[よねか]|[。！？])?$"
)


def japanese_frames(text: str) -> bool:
    text = japanese_analysis_text(text)
    clauses = JA_CASE_BOUNDARY.split(text)
    clause_edges = [edge[0] for edge in JA_CASE_BOUNDARY.finditer(text)] + [""]
    for clause, edge in zip(clauses, clause_edges, strict=True):
        if (
            edge != "と"
            and (match := JA_DOUBLE_ACTOR.search(clause))
            and not JA_AFFECTED_HEADS.search(match["second"])
        ):
            return False
        if (match := JA_DOUBLE_OBJECT.search(clause)) and not (
            JA_ROUTE_HEAD.search(match["first"]) or JA_ROUTE_HEAD.search(match["second"])
        ):
            return False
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


PASSIVE_MARKERS = frozenset(marker for markers in PASSIVE_OBLIQUES.values() for marker in markers)


def licenses_frames(text: str) -> bool:
    return not is_japanese(text) or japanese_frames(text)


CLEAR_INTRANSITIVE_FORMS = {"slept", "died", "wept"}


OBLIQUE_ONLY_GAPS = {
    "agree",
    "bike",
    "chat",
    "clash",
    "complain",
    "confer",
    "conspire",
    "go",
    "joke",
    "lie",
    "listen",
    "look",
    "seem",
    "skate",
    "sleep",
    "sound",
    "stare",
    "surrender",
    "wait",
}
ADJUNCT_OBJECT_REQUIRED = {
    "annoy",
    "bore",
    "disturb",
    "heal",
    "help",
    "hurt",
    "see",
    "shock",
    "take",
}
MOTION_WITH_OBJECT = {"escape", "flee", "run", "turn", "walk"}
IRREGULAR_NO_DIRECT_GAP = {"gone", "went", "lay", "lain"}
CHAIN_PLACEMENT = {"put", "place", "set", "insert", "position", "store", "tuck"}
CHAIN_LOCATIVE_HEADS = {"in", "into", "inside", "on", "onto", "under", "behind", "beside"}


MAKE_FORMS = {"make", "makes", "made", "making"}
DIRECTIVE_CONTROL_LEMMAS = {"persuade", "coerce", "entice", "prompt", "order", "compel"}


OPTIONAL_SUBJECT_CONTROL = {"want", "need", "expect", "like", "prefer", "wish"}
REQUIRED_OBJECT_CONTROL = DIRECTIVE_CONTROL_LEMMAS | {
    "force",
    "invite",
    "allow",
    "permit",
    "encourage",
    "urge",
    "tell",
    "ask",
    "remind",
    "instruct",
}
OBJECT_CONTROL = OPTIONAL_SUBJECT_CONTROL | REQUIRED_OBJECT_CONTROL


def predicate_projections(word: str, categories: set[str]) -> set[str]:
    forms = {tag[2:] for tag in categories if tag.startswith("V_")}
    labels = {f"PASSIVE_MARKER_{word}"} if word in PASSIVE_MARKERS else set()
    if word in CHAIN_LOCATIVE_HEADS:
        labels.add("CHAIN_LOCATIVE_HEAD")
    if not forms:
        return labels

    roots = tuple(inflection_stems(word))
    stem = IRREGULAR.get(word) or next((root for root in roots if root in EN_PREDICATES), "")
    frame = EN_PREDICATES.get(stem, DEFAULT)
    possible_object = frame.licenses([Role.OBJECT])
    clear_intransitive = word in CLEAR_INTRANSITIVE_FORMS
    roots = set(roots)

    if roots & OBJECT_CONTROL:
        labels.update(f"OBJECT_CONTROL_GAP_{form}" for form in forms)
    if roots & CHAIN_PLACEMENT:
        labels.update(f"LOCATIVE_GAP_{form}" for form in forms)

    # The active projection realizes the selected direct-object slot.
    if word in MAKE_FORMS:
        labels.update(f"MAKE_{form}" for form in forms)
    elif roots & OBJECT_CONTROL and word != "like":
        family = "OPTIONAL_CONTROL" if roots & OPTIONAL_SUBJECT_CONTROL else "REQUIRED_CONTROL"
        labels.update(f"{family}_{form}" for form in forms)
    elif not any(f"DO_ACTION_{form}" in categories for form in forms):
        if not possible_object or clear_intransitive:
            active = "OBJECTLESS"
        elif Role.OBJECT in frame.required or roots & DIRECTIVE_CONTROL_LEMMAS:
            active = "TRANSITIVE"
        else:
            active = "ACTIVE"
        labels.update(
            f"{'TRANSITIVE' if word == 'fell' and form == 'BASE' else active}_{form}"
            for form in forms
        )

    # Direct extraction opens the same slot; passive promotes it or a selected oblique.
    if (
        not clear_intransitive
        and word not in IRREGULAR_NO_DIRECT_GAP
        and not roots & (OBLIQUE_ONLY_GAPS | {"hope"})
        and (possible_object or "swim" in roots)
    ):
        directional = roots & MOTION_WITH_OBJECT or word in {"ran", "fled"}
        gap_family = "MOTION_GAP" if directional else "OPEN"
        labels.update(f"{gap_family}_{form}" for form in forms)
    if "ING" in forms and not roots & ADJUNCT_OBJECT_REQUIRED and frame.licenses([]):
        labels.add("COMPLETE_PROGRESSIVE")
    if "PART" in forms and word not in PASSIVE_MARKERS:
        markers = set().union(*(PASSIVE_OBLIQUES.get(root, ()) for root in roots))
        labels.update(f"PASSIVE_PART_{marker}" for marker in markers)
        if not markers and possible_object:
            labels.add("PASSIVE_PART")
    return labels


PARTICLE_FRAMES = {
    "apart": (
        {"break", "broke", "broken", "come", "came", "fall", "fell", "fallen"},
        {"break", "broke", "broken", "cut", "pry", "pull", "rip", "tear", "tore", "torn"},
    ),
    "away": (
        {"fade", "pass", "slip", "waste"},
        {
            "burn",
            "call",
            "chase",
            "clear",
            "drive",
            "drove",
            "driven",
            "give",
            "gave",
            "given",
            "put",
            "scare",
            "send",
            "sent",
            "sweep",
            "swept",
            "take",
            "took",
            "taken",
            "throw",
            "threw",
            "thrown",
            "wash",
        },
    ),
    "up": (
        {
            "speak",
            "spoke",
            "spoken",
            "stand",
            "stood",
            "wake",
            "woke",
            "woken",
            "sit",
            "sat",
            "get",
            "got",
            "gotten",
            "show",
            "showed",
            "shown",
        },
        {"wake", "woke", "woken", "show", "showed", "shown"},
    ),
    "by": ({"drop", "stop"}, set()),
    "asleep": ({"fall", "fell", "fallen"}, set()),
    "out": ({"die", "fade", "black", "zone"}, {"take", "took", "taken", "put", "call"}),
}
BOUND_PARTICLES = {"away", "apart", "up", "asleep", "out"}


def particle_projections(word: str, particle: str, categories: set[str]) -> tuple[set[str], bool]:
    frame = PARTICLE_FRAMES.get(particle)
    if frame is None:
        return set(), False
    forms = {tag[2:] for tag in categories if tag.startswith("V_")}
    if not forms:
        return set(), False

    objectless, transitive = frame
    roots = set(inflection_stems(word))
    projections = set()
    if roots & objectless:
        projections.update(f"OBJECTLESS_{form}" for form in forms)
    if roots & transitive:
        for form in forms:
            projections.update((f"TRANSITIVE_{form}", f"OPEN_{form}"))
        if "PART" in forms:
            projections.add("PASSIVE_PART")
    return projections, bool(roots & objectless and particle in BOUND_PARTICLES)
