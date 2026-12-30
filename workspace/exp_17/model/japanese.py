import re

CASE_COLLISION = re.compile(r"[がをへ][をへ]|[をへにで]が|[にで]を|[をへ]に")
CASE_BOUNDARY_COLLISION = re.compile(r"(?:がに|をで)(?=[一-龯ァ-ヿ、]|ください|$)")
DOUBLE_OBJECT = re.compile(r"のを[一-龯ァ-ヿー]+を[^てで、。]*$")
CONVERB_CASE = re.compile(r"[いきぎしちにびみりっん]て[がをへ]")
POLITE_COLLISION = re.compile(
    r"(?:ました|ください)(?:た|ます)|(?:ます|です)た"
    r"|(?:です|ました|ます)を(?:か|だ|$)"
    r"|(?:[るうくぐつぬぶむ]|(?<!ま)す)ま(?:す|した|せん)"
)
ADJECTIVE_COLLISION = re.compile(r"ないか(?:った|ろ)|いく(?:な[るっり]|す[るりっ]|した)")
PREDICATE_CASE = re.compile(r"の[はが][^、。]+[がを](?:だ|だった|です|でした)(?:よ|ね)?$")
ASSERTION_END = re.compile(r"[いうくぐすつぬぶむるたんだれえかねよわぞさなろ]$")
NA_ENDING = re.compile(r"い(?:です|だ|だった|でした)?$")


CLAUSE_CONSTRAINTS = (
    CASE_COLLISION,
    CASE_BOUNDARY_COLLISION,
    DOUBLE_OBJECT,
    CONVERB_CASE,
    POLITE_COLLISION,
    ADJECTIVE_COLLISION,
    PREDICATE_CASE,
)
NOMINAL_FRAGMENT = re.compile(r"(?:[るうくぐすつぬぶむた]|ない)[一-龯ァ-ヿ][一-龯ァ-ヿー]*$")
REDUNDANT_NOMINALIZER = re.compile(r"[るうくぐすつぬぶむ]のことができ")


class Japanese:
    def __init__(self, na_adjectives: list[str], i_adjectives: list[str]) -> None:
        self.na_adjectives = frozenset(na_adjectives)
        self.i_adjectives = frozenset(i_adjectives)
        self.na_endings = tuple(na_adjectives)
        self.max_stem = max(map(len, self.na_adjectives | self.i_adjectives), default=0)

    def licenses_adjective_ending(self, text: str) -> bool:
        ending = NA_ENDING.search(text)
        if ending:
            boundary = ending.start()
            for length in range(min(self.max_stem, boundary), 0, -1):
                stem = text[boundary - length : boundary]
                if stem in self.i_adjectives:
                    return True
                if stem in self.na_adjectives:
                    return False
        return True

    def accepts(self, sentence: str) -> bool:
        text = "".join(sentence.split()).rstrip("。！？?!」")
        if text.endswith("な") and text[:-1].endswith(self.na_endings):
            return False
        return (
            not REDUNDANT_NOMINALIZER.search(text)
            and (NOMINAL_FRAGMENT.search(text) or ASSERTION_END.search(text)) is not None
            and not any(rule.search(text) for rule in CLAUSE_CONSTRAINTS)
            and self.licenses_adjective_ending(text)
        )
