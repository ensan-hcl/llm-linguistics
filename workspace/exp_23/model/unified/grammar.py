from functools import cache

from llm_linguistics.chart import first_characters, index_lexicon, recognize

from ..repairs import Repaired
from . import cjk, english
from .constraints import compatible
from .productions import compile_rules


@cache
def mandarin_chart():
    rules = compile_rules("zh")
    lexicon = cjk.mandarin()
    return first_characters(rules, lexicon), index_lexicon(lexicon)


class Unified(Repaired):
    def base(self, text: str) -> bool:
        if self.language == "en":
            surface, lexicon = english.analysis(text)
        else:
            surface, lexicon = cjk.analysis(self.language, text)
        if not surface or not compatible(self.language, text, surface):
            return False
        rules = compile_rules(self.language)
        if self.language == "zh":
            first, lexical_index = mandarin_chart()
            return recognize(surface, rules, lexicon, "ROOT", first, lexical_index)
        return recognize(surface, rules, lexicon)
