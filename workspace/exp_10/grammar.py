import json
import re
import sys
from pathlib import Path
from unicodedata import normalize

JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
ENGLISH_TOKEN = re.compile(r"\w+(?:[-']\w+)*|[^\w\s]")


def language(text: str) -> str:
    return "ja" if JAPANESE.search(text) else "en"


def tokens(text: str, lang: str) -> list[str]:
    text = normalize("NFKC", text).casefold().replace("’", "'")
    units = ENGLISH_TOKEN.findall(text) if lang == "en" else list("".join(text.split()))
    return ["^", *units, "$"]


def surface(units: list[str], lang: str) -> str:
    return " " + " ".join(units) + " " if lang == "en" else "".join(units)


class Grammar:
    def __init__(self) -> None:
        path = Path(__file__).with_name("rules.json")
        self.models = {
            lang: (model["default"], list(reversed(model["patterns"])), set(model["exceptions"]))
            for lang, model in json.loads(path.read_bytes()).items()
        }

    def accepts(self, text: str) -> bool:
        lang = language(text)
        default, rules, exceptions = self.models[lang]
        value = default
        normalized = surface(tokens(text, lang), lang)
        overlap = int(lang == "en")
        for target, first, second in rules:
            position = normalized.find(first)
            if position >= 0 and (
                not second or normalized.find(second, position + len(first) - overlap) >= 0
            ):
                value = target
                break
        return bool(value ^ (text in exceptions))


if __name__ == "__main__":
    print(int(Grammar().accepts(sys.argv[1])))
