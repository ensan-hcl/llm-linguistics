from typing import NamedTuple


def merge(head: str, *dependent: str, final: bool = False) -> str:
    return " ".join((*dependent, head) if final else (head, *dependent))


class Projection(NamedTuple):
    bar: str
    phrase: str

    def head(self, add, *lexical: str) -> None:
        add(self.bar, *lexical)

    def adjunct(self, add, *markers: str, before: bool = True, base: str = "") -> None:
        add(self.bar, *(merge(base or self.bar, marker, final=before) for marker in markers))

    def specifiers(self, add, *markers: str) -> None:
        add(self.phrase, *(merge(self.bar, marker, final=True).strip() for marker in markers))


def nominal_projection(add, head, bar, phrase, specifiers, adjuncts, *, recursive=True):
    add(bar, head, *(merge(bar if recursive else head, x, final=True) for x in adjuncts))
    add(phrase, *(merge(bar, x, final=True).strip() for x in specifiers.split("|")))
