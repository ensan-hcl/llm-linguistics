from llm_linguistics.chart import Rule


class Copies:
    def __init__(self, rules: dict[str, list[Rule]], explicit: bool) -> None:
        self.rules = rules
        self.explicit = explicit

    def site(self, chain: str, upper: bool, *words: str) -> Rule:
        if not self.explicit:
            return words
        level = "HIGH" if upper else "LOW"
        label = f"COPY_{chain}_{level}"
        # A site is specific to its material, so alternatives cannot cross-combine.
        if words:
            label += "_" + "_".join(words)
        self.rules.setdefault(label, [words])
        return (label,)


def english_copies(rules: dict[str, list[Rule]], explicit: bool) -> None:
    copies = Copies(rules, explicit)
    for rule, alternatives in list(rules.items()):
        rewritten = []
        category = rule.removesuffix("_POLAR")
        for rhs in alternatives:
            if (
                category in {"QUESTION", "EMBED"}
                and len(rhs) > 1
                and rhs[0] in {"@WH_GAP", "@WHDET"}
                and any("GAP" in symbol for symbol in rhs[1:] if not symbol.startswith("@"))
            ):
                boundary = 2 if rhs[0] == "@WHDET" else 1
                rhs = (*copies.site("OBJECT", True, *rhs[:boundary]), *rhs[boundary:])
            elif category in {"NP_SG", "NP_PL"} or category.startswith("NP_SG_"):
                if len(rhs) == 3 and rhs[1] == "@REL_OBJECT":
                    rhs = (rhs[0], *copies.site("OBJECT", True, rhs[1]), rhs[2])
                elif len(rhs) == 3 and rhs[1] == "@REL_SUBJECT":
                    rhs = (
                        rhs[0],
                        *copies.site("SUBJECT", True, rhs[1]),
                        *copies.site("SUBJECT", False),
                        rhs[2],
                    )
            elif category in {"GAP_TAIL", "STRANDED"} and category not in rhs and rule not in rhs:
                boundary = 1 if rhs and rhs[0] == "@PREP" else 0
                rhs = (*rhs[:boundary], *copies.site("OBJECT", False), *rhs[boundary:])
            rewritten.append(rhs)
        rules[rule] = rewritten


def mandarin_copies(rules: dict[str, list[Rule]], explicit: bool) -> None:
    copies = Copies(rules, explicit)
    wh = ("NP", "@WHADV", "PRED")
    rules["ROOT"] = [
        (*copies.site("IN_SITU", True), "NP", *copies.site("IN_SITU", False, "@WHADV"), "PRED")
        if rhs == wh
        else rhs
        for rhs in rules["ROOT"]
    ]
    if not explicit:
        return
    # Expand the original modifier disjunction without changing its admissible phrases.
    rules["NBAR"] = [
        option
        for rhs in rules["NBAR"]
        for option in (
            (
                ("NP", "的", "@N"),
                ("@A", "的", "@N"),
                ("REL", "的", *copies.site("RELATIVE", True, "@N")),
            )
            if rhs == ("MODIFIER", "的", "@N")
            else (rhs,)
        )
    ]
    rules["REL"] = [
        (*rhs, *copies.site("RELATIVE", False))
        if rhs == ("NP", "HEADLESS_PRED")
        else (*copies.site("RELATIVE", False), *rhs)
        if rhs == ("HEADLESS_PRED", "NP")
        else rhs
        for rhs in rules["REL"]
    ]


def copy_schema(operators, clauses, *, subject="", in_situ=False):
    """Compile a silent high site for in-situ material, or a silent low site for fronting."""
    return tuple(
        " ".join(filter(None, (subject, operator, clause) if in_situ else (operator, clause)))
        for operator in operators
        for clause in clauses
    )
