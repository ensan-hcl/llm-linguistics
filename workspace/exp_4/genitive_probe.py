from .grammar import Grammar


class GenitiveRelative(Grammar):
    def __init__(self, *, allow_object: bool) -> None:
        self.allow_object = allow_object
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        add = self.add
        add("NOM_GENITIVE", "NP", "の")
        add("NOM_GENITIVE", "@WH", "の")
        signatures = {name: signature for signature, name in self._argument_table.items()}
        defined: set[str] = set()
        for alternative in self.rules["CLAUSE_adnom"]:
            if len(alternative) != 2:
                continue
            args, predicate = alternative
            if args not in signatures or "_adnom_" in predicate:
                continue
            genitive = f"GENITIVE_{args}"
            add("CLAUSE_GENITIVE_ADNOM", genitive, predicate)
            if genitive in defined:
                continue
            defined.add(genitive)
            _, accusative, negative, adjuncts, *_ = signatures[args]
            modifiers = f"{genitive}_MODIFIERS"
            add(modifiers)
            for adjunct in adjuncts:
                add(modifiers, modifiers, adjunct)
            if negative:
                add(modifiers, modifiers, "NPI_FREE")
            add(genitive, modifiers, "NOM_GENITIVE", modifiers)
            if self.allow_object and accusative is not None:
                add(genitive, modifiers, "NOM_GENITIVE", modifiers, accusative, modifiers)
                add(genitive, modifiers, accusative, modifiers, "NOM_GENITIVE", modifiers)
        for head in tuple(self.rules):
            if ("CLAUSE_adnom", head) in self.rules[head]:
                add(head, "CLAUSE_GENITIVE_ADNOM", head)
