import re

ENGLISH_TOKEN = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[^\w\s]")
JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def is_japanese(text: str) -> bool:
    return JAPANESE.search(text) is not None


def japanese_clause_text(text: str) -> str:
    return "".join(text.split()).rstrip("。！？?!」")
