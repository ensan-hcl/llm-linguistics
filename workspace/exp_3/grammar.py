from collections import defaultdict

from workspace.exp_2.grammar import Grammar as ChartGrammar

from .lexicon import PARTICLES, build_lexicon


class Grammar(ChartGrammar):
    def __init__(self):
        self.lexicon = build_lexicon()
        self.rules = defaultdict(list)
        self._define_current()
        self.rules = dict(self.rules)

    def _define_current(self) -> None:
        add = self.add
        for form in ("plain", "polite"):
            add("ROOT", f"CLAUSE_{form}")
            for particle in ("か", "ね", "よ", "よね", "かな"):
                add("ROOT", f"CLAUSE_{form}", particle)
        add("NP", "@N")
        add("NP", "COUNT")
        add("NP", "@DET", "NP")
        add("NP", "NP", "の", "NP")
        add("NP", "@WH", "の", "NP")
        for coordinator in ("と", "や"):
            add("NP", "NP", coordinator, "NP")
        for focus in ("だけ", "など"):
            add("NP", "NP", focus)
        add("NP", "CLAUSE_adnom", "NP")
        add("NP", "CLAUSE_adnom", "の")
        add("COUNT", "@NUM", "@COUNTER")

        for particle in PARTICLES:
            add("ARG", "NP", particle)
        for particle in ("が", "に", "で", "へ", "と", "から", "まで"):
            add("ARG", "@WH", particle)
        add("ARG", "@WH", "も", "が")
        add("ARG", "@WH", "でも")
        add("ARG", "@ADV")
        add("ARG", "COUNT")
        add("ARG", "@NA", "に")
        for conjunction in ("と", "か", "から", "けれど", "けど"):
            add("ARG", "CLAUSE_plain", conjunction)
        for conjunction in ("か", "と", "から", "けれど"):
            add("ARG", "CLAUSE_polite", conjunction)
        for conjunction in ("ように", "ので", "のに"):
            add("ARG", "CLAUSE_adnom", conjunction)
        for conjunction in ("ので", "のに"):
            add("ARG", "NP", "な", conjunction)
        add("ARG", "CLAUSE_te")
        add("ARG", "CLAUSE_te", "から")
        add("ARG", "CLAUSE_te", "も")
        add("ARG", "CLAUSE_cond")
        add("ARG", "CLAUSE_stem", "ながら")
        add("ARG", "CLAUSE_stem", "に")
        add("NPI", "@NEG_ADV")
        add("NPI", "NP", "しか")
        for particle in ("に", "で", "へ", "から", "まで"):
            add("NPI", "NP", particle, "しか")

        forms = ("plain", "adnom", "polite", "te", "cond", "stem")
        for frame in ("I", "T", "P"):
            for polarity in ("pos", "neg"):
                args = f"ARGS_{frame}_{polarity}"
                zero = f"{args}_0"
                one = f"{args}_1"
                add(zero)
                add(zero, zero, "ARG")
                add(args, zero)
                if frame in ("T", "P"):
                    # At most one accusative phrase per clause; WH phrases share the constraint.
                    add(one, zero, "NP", "を")
                    add(one, zero, "@WH", "を")
                    add(one, one, "ARG")
                    add(args, one)
                if polarity == "neg":
                    add(zero, zero, "NPI")
                    if frame in ("T", "P"):
                        add(one, one, "NPI")
                for form in forms:
                    if form == "stem" and polarity == "neg":
                        continue
                    clause = f"CLAUSE_{form}"
                    pred = f"PRED_{frame}_{form}_{polarity}"
                    verb = f"VERB_{frame}_{form}_{polarity}"
                    add(clause, args, pred)
                    add(pred, verb)
                    add(verb, f"@V{frame}_{form}_{polarity}")
                    add(verb, f"VERB_{frame}_te_pos", f"@AUX_{form}_{polarity}")
                    add(verb, f"VERB_{frame}_stem_pos", f"@COMPOUND_{form}_{polarity}")
                    if polarity == "neg":
                        add(verb, f"VERB_{frame}_te_neg", f"@AUX_{form}_pos")
                    if frame == "I" and form != "stem":
                        add(pred, f"@A_{form}_{polarity}")
                        add(pred, "NP", f"@COP_{form}_{polarity}")
                        cop = "NA" if form == "adnom" else "COP"
                        add(pred, "@NA", f"@{cop}_{form}_{polarity}")
