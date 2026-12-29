from workspace.exp_4.grammar import Grammar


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
