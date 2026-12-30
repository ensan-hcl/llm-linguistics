import json
import lzma
import re
from pathlib import Path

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
PREDICATE_CASE = re.compile(r"[るた]をだ$")
ASSERTION_END = re.compile(r"[いうくぐすつぬぶむるたんだれえかねよわぞさなろ]$")
NA_ENDING = re.compile(r"い(?:です|だ|だった|でした)?$")


class Japanese:
    def __init__(self, path: Path) -> None:
        forms = json.loads(lzma.decompress(path.read_bytes()))
        self.na = set(forms["na"])
        self.i = set(forms["i"])
        self.max_stem = max(map(len, self.na | self.i), default=0)

    def accepts(self, sentence: str) -> bool:
        text = "".join(sentence.split()).rstrip("。！？?!」")
        if not ASSERTION_END.search(text):
            return False
        if any(
            pattern.search(text)
            for pattern in (
                CASE_COLLISION,
                CASE_BOUNDARY_COLLISION,
                DOUBLE_OBJECT,
                CONVERB_CASE,
                POLITE_COLLISION,
                ADJECTIVE_COLLISION,
                PREDICATE_CASE,
            )
        ):
            return False
        ending = NA_ENDING.search(text)
        if ending:
            boundary = ending.start()
            for length in range(min(self.max_stem, boundary), 1, -1):
                stem = text[boundary - length : boundary]
                if stem in self.i:
                    break
                if stem in self.na:
                    return False
        return True
