from ..mandarin.lexicon import ADJECTIVES, INTRANSITIVE, TRANSITIVE


def compatible(language: str, text: str, surface: str) -> bool:
    if language == "ja":
        return "しか" not in surface or any(
            mark in surface for mark in ("ない", "ません", "なかった")
        )
    if language == "zh" and surface.endswith("吗"):
        subordinates = ("说", "问", "知道", "觉得", "发现", "以为", "听说")
        if not any(word in surface for word in subordinates):
            if any(wh in surface for wh in ("谁", "什么", "为什么", "怎么", "哪")):
                return False
            if any(
                f"{word}不{word}" in surface
                for word in (*TRANSITIVE, *INTRANSITIVE, *ADJECTIVES, "是")
            ):
                return False
    if language == "en" and " ever " in f" {surface.lower()}":
        triggers = ("not ", "no ", "nobody ", "nothing ", "never ", "hardly ", "if ", "whether ")
        return text.rstrip().endswith("?") or any(mark in surface.lower() for mark in triggers)
    return True
