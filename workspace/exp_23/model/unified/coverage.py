import re

from ..bilingual.frames import licenses_frames
from ..bilingual.japanese import Japanese
from ..bilingual.polarity import licenses_polarity
from ..bilingual.text import japanese_clause_text
from .grammar import Unified

# A chart rejection is diagnostic only where the compact Japanese inventory
# covers the frame: one finite lexical predicate and overt simple case marking.
SIMPLE_PREDICATE = re.compile(
    r"(?:読(?:む|んだ|んでいる)|書(?:く|いた)|食べ(?:る|た)|"
    r"見(?:る|た)|走(?:る|った)|歩(?:く|いた)|寝(?:る|た)|"
    r"帰(?:る|った)|行(?:く|った)|使(?:う|った)|"
    r"買(?:う|った)|運(?:ぶ|んだ))$"
)
COMPLEX = re.compile(r"[,、。！？「」]|(?:ので|のに|こと[をがは]|けれど|のを|たまま|によって)")


class CoverageUnified(Unified):
    def __init__(self, language: str) -> None:
        super().__init__(language)
        if language == "ja":
            self.open_japanese = Japanese()

    def base(self, text: str) -> bool:
        if self.language != "ja":
            return super().base(text)
        if not licenses_frames(text) or not licenses_polarity(text):
            return False
        surface = japanese_clause_text(text)
        if SIMPLE_PREDICATE.search(surface) and not COMPLEX.search(surface):
            return super().base(text)
        return self.open_japanese.accepts(text)
