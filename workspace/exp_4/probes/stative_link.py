from ..grammar import Grammar


class PostLinkStative(Grammar):
    def _define_current(self) -> None:
        super()._define_current()
        for polarity in ("pos", "neg"):
            arguments = self._arguments("J", polarity)
            for (state,) in self.rules[arguments]:
                for rhs in tuple(self.rules[state]):
                    if len(rhs) == 2 and rhs[-1] == "NOM":
                        self.add(state, rhs[0], "LINK_TE", "NOM")
