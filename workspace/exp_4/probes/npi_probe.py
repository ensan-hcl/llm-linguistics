from ..grammar import Grammar


class FreeNPIOrder(Grammar):
    ordered_npi = False


class BroadNPITopic(Grammar):
    def __init__(self, scope: str) -> None:
        self.scope = scope
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        object_states = tuple(
            f"{name}_" for signature, name in self._argument_table.items() if signature[1]
        )
        for lhs, alternatives in self.rules.items():
            if self.scope == "any" or lhs.startswith(object_states):
                self.rules[lhs] = [
                    (*rhs[:-1], "TOPIC") if rhs[-1:] == ("TOPIC_LEXICAL",) else rhs
                    for rhs in alternatives
                ]
            elif self.scope == "object_only":
                self.rules[lhs] = [rhs for rhs in alternatives if rhs[-1:] != ("TOPIC_LEXICAL",)]
        if self.scope != "object":
            del self.rules["TOPIC_LEXICAL"]
            del self.rules["NP_LEXICAL"]
