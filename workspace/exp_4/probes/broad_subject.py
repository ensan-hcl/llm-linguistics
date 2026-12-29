from ..grammar import Grammar

BODY_PARTS = {"手", "足", "指", "目", "口", "頭", "耳", "顔", "鼻", "背", "声", "首", "体"}


class BodyPartVocabulary(Grammar):
    extra_nouns = {**Grammar.extra_nouns, **dict.fromkeys(BODY_PARTS, ("N_BODY_PART",))}
    extra_noun_classes = {**Grammar.extra_noun_classes, "N_BODY_PART": BODY_PARTS}


class GeneralizedIntransitiveSubject(BodyPartVocabulary):
    double_nominative = Grammar.double_nominative | {"I"}


class BodyPartSubject(BodyPartVocabulary):
    def __init__(
        self, *, replace_adjective_double: bool = False, intervening_adjuncts: bool = False
    ) -> None:
        self.relational_frames = ("I", "A") if replace_adjective_double else ("I",)
        self.intervening_adjuncts = intervening_adjuncts
        if replace_adjective_double:
            self.double_nominative = self.double_nominative - {"A"}
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        modifiers = ()
        if self.intervening_adjuncts:
            projection = "BROAD_SUBJECT_MODIFIERS"
            modifiers = (projection,)
            self.add(projection)
            for modifier in ("DAT_TIME", "LOC", "@ADV"):
                self.add(projection, projection, modifier)
        self.add("NOM_BODY_RELATION", "NP_CORE_RECIPIENT", "が", *modifiers, "@N_BODY_PART", "が")
        for frame in self.relational_frames:
            for polarity in ("pos", "neg"):
                arguments = self._arguments(frame, polarity)
                for (state,) in self.rules[arguments]:
                    for rhs in tuple(self.rules[state]):
                        if len(rhs) == 2 and rhs[1] == "NOM":
                            self.add(state, rhs[0], "NOM_BODY_RELATION")
