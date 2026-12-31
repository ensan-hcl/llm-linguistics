import re

from .constructions import (
    BECOME_RESULT,
    CAUSED_RESULT,
    CLEFT_FOCUS,
    JAPANESE_I_ENDPOINTS,
    JAPANESE_NA_ENDPOINTS,
)
from .frames import JA_CASE_BOUNDARY, Role

I_ENDPOINT = "|".join(sorted(JAPANESE_I_ENDPOINTS, key=lambda word: (-len(word), word)))
NA_ENDPOINT = "|".join(sorted(JAPANESE_NA_ENDPOINTS, key=lambda word: (-len(word), word)))
FINITE_END = r"(?:[るうくぐつすむぬぶ]|た|[いん]だ|ない|なかった|ます|ました|ません)"
WRITTEN_STEM = r"[一-龯ァ-ヿー]{1,12}(?:[ぁ-ん]{0,4}[いきぎしちびみり][一-龯ァ-ヿー]{1,12}){0,2}"
VERBAL_PREDICATE = rf"(?:{WRITTEN_STEM}[ぁ-ん]{{0,10}}{FINITE_END}|した|する)"
BECOME = re.compile(r"な(?:る|った|らない|らなかった|ります|りました|りません)")
RESULT = re.compile(
    rf"(?P<case>[がはを])(?:(?:{I_ENDPOINT})(?P<i_link>く|い(?:に)?)|"
    rf"(?:{NA_ENDPOINT})(?P<na_link>[にな]))(?P<event>{VERBAL_PREDICATE}|{BECOME.pattern})"
    r"(?=[よねか]?$|まで|ので|のに)"
)
NOMINAL_CONTINUATION = re.compile(r"[一-龯ァ-ヿー]{1,12}(?:[をがはへの]|で(?:す|し)|だ$)")
INTRANSITIVE_RESULT = re.compile(
    r"(?:閉まっ|開い|落ち|消え|止まっ|割れ|乾い|壊れ|倒れ|集まっ|汚れ|冷め)て"
    r"(?:ある|あった|ありません|あります)(?=[よねか]?$|ので|のに)"
)
DOUBLE_PLACEMENT_GOAL = re.compile(
    r"(?:資料|書類|手紙|本|雑誌|箱|荷物|ノート|鍵)に"
    r"[一-龯ァ-ヿー]{1,12}の(?:上|下|中|横|奥)に(?:置い|並べ|しまっ)て"
    r"(?:ある|あった|あります)(?=[よねか]?$|ので|のに)"
)
FOCUS_MARKERS = {
    "が": Role.SUBJECT,
    "を": Role.OBJECT,
    "に": Role.OBLIQUE,
    "で": Role.OBLIQUE,
    "と": Role.OBLIQUE,
    "から": Role.OBLIQUE,
}
FOCUS_CASE = "|".join(FOCUS_MARKERS)
CLEFT = re.compile(
    rf"(?P<clause>[^、。！？]+{FINITE_END})のは、?(?P<focus>[^、。！？]{{1,35}}?)"
    rf"(?P<case>{FOCUS_CASE})?(?P<copula>だ(?:った)?|である|(?:なの)?です(?:か)?)(?:[よね])?$"
)
PATH_CAUSATIVE = re.compile(
    r"(?:歩かせ|走らせ|通さ|通し|渡らせ|渡さ)(?:る|た|せた|ない|ます|ました)$"
)
BODY_PART = re.compile(r"(?:頭|頬|顔|腕|足|手|背中|肩|腹|膝|胸|首)$")
CONTACT_PREDICATE = re.compile(r"(?:殴|叩|打|傷つけ|押|蹴|つか|撫)[ぁ-ん]{1,8}$")
QUESTION_FOCUS = re.compile(r"(?:誰|だれ|何|なに|どなた|どの[一-龯ァ-ヿー]{1,10})$")
SECOND_FOCUS_ARGUMENT = re.compile(r"[一-龯ァ-ヿー]+(?:を|に)[一-龯ァ-ヿー]+")


def licenses_resultatives(text: str) -> bool:
    for clause in JA_CASE_BOUNDARY.split(text):
        if INTRANSITIVE_RESULT.search(clause):
            return False
        if DOUBLE_PLACEMENT_GOAL.search(clause) and not CAUSED_RESULT.licenses(
            [Role.GOAL, Role.GOAL]
        ):
            return False
        match = RESULT.search(clause)
        if not match:
            continue
        event = match["event"]
        if event.endswith(("です", "でした", "である")) or NOMINAL_CONTINUATION.match(event):
            continue
        if (match["i_link"] and match["i_link"] != "く") or match["na_link"] == "な":
            return False
        construction = BECOME_RESULT if BECOME.fullmatch(event) else CAUSED_RESULT
        overt = [Role.OBJECT] if match["case"] == "を" else []
        if not construction.licenses(overt):
            return False
    return True


def licenses_clefts(text: str) -> bool | None:
    match = CLEFT.search(text)
    if not match:
        return None
    focus = match["focus"]
    if SECOND_FOCUS_ARGUMENT.search(focus) and not re.search(FINITE_END + r"[一-龯ァ-ヿー]", focus):
        return False
    if not (marker := match["case"]):
        return True
    slot = FOCUS_MARKERS[marker]
    if not CLEFT_FOCUS.licenses(slot):
        return False
    if slot is Role.OBLIQUE:
        return True
    if slot is not Role.OBJECT:
        return False
    source = match["clause"]
    return bool(
        PATH_CAUSATIVE.search(source)
        or (BODY_PART.search(focus) and CONTACT_PREDICATE.search(source) and "を" in source)
        or (
            QUESTION_FOCUS.fullmatch(focus)
            and match["copula"].endswith("か")
            and "を" not in source
        )
    )
