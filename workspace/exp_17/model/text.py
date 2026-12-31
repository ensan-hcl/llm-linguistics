import re
from unicodedata import normalize

ENGLISH_TOKEN = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[^\w\s]")
JAPANESE_PUNCTUATION = str.maketrans(",?!", "、？！")
JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]")


def is_japanese(text: str) -> bool:
    return JAPANESE.search(text) is not None


def japanese_analysis_text(text: str) -> str:
    analysis = "".join(text.split())
    analysis = normalize("NFKC", analysis)
    analysis = analysis.translate(JAPANESE_PUNCTUATION)
    if analysis.endswith("."):
        analysis = analysis[:-1] + "。"
    return analysis


def japanese_clause_text(text: str) -> str:
    return japanese_analysis_text(text).rstrip("。！？」")
