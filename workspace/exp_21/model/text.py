import re
from unicodedata import normalize

ENGLISH_TOKEN = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[^\w\s]")
NEGATIVE_AUXILIARIES = {"ca": "can", "wo": "will", "sha": "shall"}

POSITIVE_CLITIC_HOSTS = {
    "m": {"i"},
    "re": {"you", "we", "they", "there", "what", "who"},
    "ve": {"i", "you", "we", "they"},
    "ll": {"i", "you", "we", "they", "he", "she", "it", "there", "who", "what"},
    "d": {"i", "you", "we", "they", "he", "she", "it", "there", "who", "what"},
}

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


def tokens_for(
    sentence: str, *, keep_contraction: bool = False, split_positive_clitics: bool = False
) -> list[str]:
    normalized = sentence.strip().rstrip(".?!").replace("’", "'")
    tokens = []
    for token in ENGLISH_TOKEN.findall(normalized):
        word = token.lower()
        if token == "'" and tokens and tokens[-1].lower().endswith("s"):
            tokens[-1] += token
            continue
        if word.endswith("n't"):
            stem = word[:-3]
            negation = "n't" if keep_contraction else "not"
            tokens.extend((NEGATIVE_AUXILIARIES.get(stem, stem), negation))
        else:
            host, _, clitic = token.rpartition("'")
            if (
                split_positive_clitics
                and host
                and (
                    (clitic.lower() == "s" and host.lower() != "let")
                    or host.lower() in POSITIVE_CLITIC_HOSTS.get(clitic.lower(), ())
                )
            ):
                tokens.extend((host, "'" + clitic.lower()))
            else:
                tokens.append(token)
    return tokens
