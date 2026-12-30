import json
import re
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from .english import English
from .japanese import NA_ENDING, Japanese
from .learned import Grammar as SeedGrammar
from .storage import adverb_form, past_form, plural, progressive_form

Operation = tuple[str, ...]
ROOT = {"ed": "V_BASE", "ing": "V_BASE", "s": "V_BASE", "ly": "ADJ"}
DERIVE = {"ed": past_form, "ing": progressive_form, "s": plural, "ly": adverb_form}
LABELS = {"ed": {"V_PAST", "V_PART"}, "ing": {"V_ING"}, "s": {"V_SG"}, "ly": {"ADVERB"}}


class RevisedEnglish(English):
    def __init__(self, seed: English, operations: Sequence[Operation]) -> None:
        self.open = seed.open
        self.closed = seed.closed
        self.rules = {head: rules.copy() for head, rules in seed.rules.items()}
        self.productive_paradigms = ("en_resource", "paradigms") in operations
        self.forms = defaultdict(set)
        self.extra = defaultdict(set)
        self.blocked = defaultdict(set)
        for operation, *args in operations:
            match operation:
                case "cfg_add":
                    head, rhs = args
                    self.rules[head].append(tuple(rhs.split()))
                case "cfg_remove":
                    head, rhs = args
                    self.rules[head].remove(tuple(rhs.split()))
                case "en_inflect":
                    (suffix,) = args
                    for root, labels in self.open.items():
                        if ROOT[suffix] in labels:
                            self.forms[DERIVE[suffix](root)].update(LABELS[suffix])
                case "en_tag" | "en_untag":
                    word, category = args
                    (self.extra if operation == "en_tag" else self.blocked)[word].add(category)

    def categories(self, token: str, position: int) -> set[str]:
        word = token.lower()
        accepted = super().categories(token, position)
        if (
            self.productive_paradigms
            and word in self.forms
            and word not in self.open
            and word not in self.closed
        ):
            accepted = {"NAME"} if position and token[0].isupper() else set()
        return (accepted | self.forms.get(word, set()) | self.extra.get(word, set())) - (
            self.blocked.get(word, set())
        )


class RevisedJapanese(Japanese):
    def __init__(self, seed: Japanese, operations: Sequence[Operation]) -> None:
        na, i = seed.na.copy(), seed.i.copy()
        self.productive_stems = any(op[0] == "ja_resource" for op in operations)
        self.syntax = []
        self.morphology = []
        for operation, *args in operations:
            match operation:
                case "ja_syntax":
                    self.syntax.append(re.compile(args[0]))
                case "ja_morphology":
                    self.morphology.append(re.compile(args[0]))
                case "ja_na":
                    na.add(args[0])
                    i.discard(args[0])
                case "ja_i":
                    i.add(args[0])
                    na.discard(args[0])
        super().__init__(list(na), list(i))

    def accepts(self, sentence: str) -> bool:
        text = "".join(sentence.split()).rstrip("。！？?!」")
        if (
            any(pattern.search(text) for pattern in self.syntax)
            or any(pattern.search(text) for pattern in self.morphology)
            or not super().accepts(sentence)
        ):
            return False
        if self.productive_stems and (ending := NA_ENDING.search(text)):
            boundary = ending.start()
            for length in range(min(self.max_stem, boundary), 0, -1):
                stem = text[boundary - length : boundary]
                if stem in self.i:
                    return True
                if stem in self.na:
                    return False
        return True


class Grammar(SeedGrammar):
    def __init__(self) -> None:
        super().__init__()
        operations = json.loads(Path(__file__).with_name("revisions.json").read_bytes())
        self.apply(operations)

    def apply(self, operations: Sequence[Operation]) -> None:
        self.english = RevisedEnglish(self.english, operations)
        self.japanese = RevisedJapanese(self.japanese, operations)
