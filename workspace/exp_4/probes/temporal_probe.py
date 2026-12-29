from llm_linguistics.chart import recognize

from ..grammar import Grammar


class TemporalBoundary(Grammar):
    def _define_current(self) -> None:
        super()._define_current()
        add = self.add
        bare_after = ("@N_AFTER",)
        self.rules["TEMPORAL_NP"].remove(bare_after)
        for rhs in self.rules["NP"]:
            add("NP_NONDEICTIC", *rhs)
        add("NP", *bare_after)
        # Bare あとで is a time adjunct, including across an explicit clause boundary.
        for polarity in ("pos", "neg"):
            pred = f"PRED_A_te_{polarity}"
            rhs = ("NP", f"@COP_te_{polarity}")
            self.rules[pred].remove(rhs)
            add(pred, "NP_NONDEICTIC", rhs[1])

        add("DAT_TIME_DEICTIC", "@N_AFTER", "で")
        for lhs, alternatives in tuple(self.rules.items()):
            if (lhs, "DAT_TIME") not in alternatives:
                continue
            base = f"{lhs}_NONLINK"
            new = (base, "DAT_TIME_DEICTIC")
            # Track whether the immediately preceding adjunct is a verbal テ-clause.
            for rhs in tuple(alternatives):
                if rhs != (lhs, "LINK_TE"):
                    add(base, *rhs)
            add(base, *new)
            add(lhs, *new)


class SinglePassPunctuation(Grammar):
    def __init__(self, *, allow_direct_clauses: bool) -> None:
        self.allow_direct_clauses = allow_direct_clauses
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        comma_rules = [rhs for rhs in self.rules["ROOT"] if rhs[-2:] == ("、", "ROOT")]
        self.rules["ROOT"] = [rhs for rhs in self.rules["ROOT"] if rhs not in comma_rules]
        if self.allow_direct_clauses:
            for lhs, _, following in comma_rules:
                self.add("ROOT", lhs, following)

    def accepts(self, sentence: str) -> bool:
        return recognize(
            self.normalize(sentence),
            self.rules,
            self.lexicon,
            first=self.first,
            lexical_index=self.lexical_index,
        )


class MarkedClauseJoin(SinglePassPunctuation):
    def __init__(self, boundary_roles: tuple[str, ...]) -> None:
        self.boundary_roles = boundary_roles
        super().__init__(allow_direct_clauses=False)

    def _define_current(self) -> None:
        super()._define_current()
        for clause in ("CLAUSE_stem", "CLAUSE_te"):
            for case in self.boundary_roles:
                self.add("ROOT", clause, case, "ROOT")
