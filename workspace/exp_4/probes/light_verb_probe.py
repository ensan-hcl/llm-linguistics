from workspace.exp_3.lexicon import inflect, verb_forms

from ..grammar import Grammar


class ContentNominals(Grammar):
    def _define_current(self) -> None:
        super()._define_current()
        add = self.add

        for category, words in self.lexicon.items():
            if category == "N" or category.startswith("N_"):
                words.discard("こと")
        for rhs in tuple(self.rules["NP"]):
            if rhs != ("CLAUSE_adnom", "の"):
                add("NP_NONCONTENT", *rhs)
        add("CONTENT_NP", "こと")
        add("CONTENT_NP", "NOMINAL_PREFIX", "CONTENT_NP")
        add("NP", "CONTENT_NP")
        for rhs in self.rules["NOM"]:
            add(
                "NOM_NONCONTENT", *("NP_NONCONTENT" if symbol == "NP" else symbol for symbol in rhs)
            )


class ContentSubjectSelection(ContentNominals):
    nominative_types = {**Grammar.nominative_types, **dict.fromkeys(("T", "Q"), "NOM_NONCONTENT")}


class LightVerbSelection(ContentNominals):
    def _define_current(self) -> None:
        super()._define_current()
        original = {lhs: tuple(alternatives) for lhs, alternatives in self.rules.items()}
        add = self.add

        verb_categories = {}
        for form, words in verb_forms(inflect("する", "suru")).items():
            category = f"VT_{form}"
            if category in self.lexicon:
                self.lexicon[category].difference_update(words)
                self.lexicon[f"LIGHT_DO_{form}"] = words
                verb_categories[f"@{category}"] = f"@LIGHT_DO_{form}"
        verbal = {lhs for lhs in original if lhs.startswith(("VERB_T_", "APPEARANCE_T"))}
        verb_names = {lhs: f"LIGHT_{lhs}" for lhs in verbal}
        for lhs in sorted(verbal):
            for rhs in original[lhs]:
                if not verbal.intersection(rhs) and not verb_categories.keys() & set(rhs):
                    continue
                if any(symbol.startswith("VERB_") and symbol not in verbal for symbol in rhs):
                    continue
                add(verb_names[lhs], *(verb_names.get(s, verb_categories.get(s, s)) for s in rhs))

        argument_names = {}
        for polarity in ("pos", "neg"):
            for controlled in (True, False) if polarity == "pos" else (False,):
                base = self._arguments("T", polarity, controlled=controlled)
                pending = [base]
                while pending:
                    lhs = pending.pop()
                    if lhs in argument_names:
                        continue
                    argument_names[lhs] = f"LIGHT_{lhs}"
                    pending.extend(
                        symbol
                        for rhs in original[lhs]
                        for symbol in rhs
                        if symbol.startswith(base)
                        and symbol in original
                        and symbol not in argument_names
                    )
        for lhs, target in argument_names.items():
            for rhs in original[lhs]:
                add(
                    target,
                    *("NOM_NONCONTENT" if s == "NOM" else argument_names.get(s, s) for s in rhs),
                )
        for lhs, alternatives in original.items():
            if lhs != "ROOT" and not lhs.startswith("CLAUSE_"):
                continue
            for rhs in alternatives:
                if not verb_names.keys() & set(rhs) or not argument_names.keys() & set(rhs):
                    continue
                add(lhs, *(argument_names.get(s, verb_names.get(s, s)) for s in rhs))
