from collections import defaultdict

from workspace.exp_3.lexicon import inflect, verb_forms, verbs

from ..grammar import Grammar


class HonorificProjection(Grammar):
    def __init__(self, *, restrict_stem: bool) -> None:
        self.restrict_stem = restrict_stem
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        stems: dict[str, set[str]] = defaultdict(set)
        for entry in verbs():
            form = inflect(entry.lemma, entry.kind).stem
            if self.restrict_stem and (entry.kind in {"suru", "kuru"} or len(form) == 1):
                continue
            frame = "X" if entry.frame in {"H", "QH"} else entry.frame
            stems[frame].add("お" + form)
        endings = verb_forms(inflect("なる", "godan"))
        for frame, forms in stems.items():
            stem = f"HONORIFIC_STEM_{frame}"
            self.lexicon[stem] = forms
            for form, words in endings.items():
                verb = f"VERB_{frame}_{form}"
                if verb in self.rules:
                    ending = f"HONORIFIC_ENDING_{form}"
                    self.lexicon[ending] = words
                    self.add(verb, f"@{stem}", "に", f"@{ending}")
