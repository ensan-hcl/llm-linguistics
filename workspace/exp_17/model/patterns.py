from collections.abc import Iterator
from functools import cache
from unicodedata import normalize

from .text import ENGLISH_TOKEN, is_japanese

Feature = tuple[str, str, str]


@cache
def surface_features(text: str) -> frozenset[Feature]:
    normalized = normalize("NFKC", text).casefold()
    if is_japanese(text):
        return frozenset(ngrams("ja", tuple("".join(normalized.split()).strip("。!?")), (2, 5), ""))
    return frozenset(ngrams("en", tuple(ENGLISH_TOKEN.findall(normalized)), (2, 4), " "))


def ngrams(
    language: str, units: tuple[str, ...], widths: tuple[int, int], separator: str
) -> Iterator[Feature]:
    for width in range(widths[0], min(widths[1], len(units) - 1) + 1):
        yield language, "start", separator.join(units[:width])
        yield language, "end", separator.join(units[-width:])
        for i in range(len(units) - width + 1):
            yield language, "contains", separator.join(units[i : i + width])
