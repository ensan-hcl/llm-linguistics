from collections import defaultdict

from llm_linguistics.chart import recognize
from workspace.exp_2.grammar import Grammar as ChartGrammar

from .lexicon import PARTICLES, build_lexicon


class Grammar(ChartGrammar):
    def __init__(self):
        self.lexicon = build_lexicon()
        self.rules = defaultdict(list)
        self._define_current()
        self.rules = dict(self.rules)

    def accepts(self, sentence: str) -> bool:
        return recognize(self.normalize(sentence), self.rules, self.lexicon)

    def _arguments(self, frame: str, polarity: str) -> str:
        """Local case and polarity constraints, shared by all clause forms."""
        args = f"ARGS_{frame}_{polarity}"
        max_nom = 2 if frame in ("S", "J") else 1
        max_acc = int(frame in ("T", "P", "S"))
        neg = polarity == "neg"

        def state(nom: int, acc: int, locked: int) -> str:
            return f"{args}_{nom}_{acc}_{locked}"

        self.add(state(0, 0, 0))
        for nom in range(max_nom + 1):
            for acc in range(max_acc + 1):
                for locked in range(2 if neg else 1):
                    here = state(nom, acc, locked)
                    self.add(args, here)
                    self.add(here, here, "ARG")
                    if frame != "J":
                        self.add(here, here, "DAT")
                    if not locked:
                        self.add(here, here, "TOPIC")
                        if nom < max_nom:
                            self.add(state(nom + 1, acc, locked), here, "NOM")
                    if acc < max_acc:
                        self.add(state(nom, acc + 1, locked), here, "ACC")
                    if neg:
                        self.add(state(nom, acc, 1), here, "NPI")
        return args

    def _define_current(self) -> None:
        add = self.add
        for form in ("plain", "polite", "directive"):
            add("ROOT", f"CLAUSE_{form}")
            for particle in ("ね", "よ", "よね", "かな"):
                add("ROOT", f"CLAUSE_{form}", particle)
        add("ROOT", "QUESTION")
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
            category = {"が": "NOM", "は": "TOPIC", "には": "TOPIC", "に": "DAT"}.get(
                particle, "ARG"
            )
            add(category, "NP", particle)
        for particle in ("が", "に", "で", "へ", "と", "から", "まで"):
            category = {"が": "NOM", "に": "DAT"}.get(particle, "ARG")
            add(category, "@WH", particle)
        add("NOM", "@WH", "も", "が")
        add("ACC", "NP", "を")
        add("ACC", "@WH", "を")
        add("ACC", "QUESTION", "を")
        add("ARG", "@WH", "でも")
        add("ARG", "@ADV")
        add("ARG", "COUNT")
        add("ARG", "@NA", "に")
        add("ARG", "@NA_STAT", "に")

        # Indirect questions permit a bare nominal; declarative だ is excluded.
        add("QUESTION", "CLAUSE_adnom", "か")
        add("QUESTION", "CLAUSE_polite", "か")
        add("QUESTION", "CLAUSE_bare", "か")
        add("ARG", "QUESTION")
        for conjunction in ("と", "から", "けれど", "けど"):
            add("ARG", "CLAUSE_plain", conjunction)
        add("ARG", "CLAUSE_directive", "と")
        for conjunction in ("と", "から", "けれど"):
            add("ARG", "CLAUSE_polite", conjunction)
        for conjunction in ("ように", "ので", "のに"):
            add("ARG", "CLAUSE_adnom", conjunction)
        for conjunction in ("ので", "のに"):
            add("ARG", "NP", "な", conjunction)
        add("ARG", "CLAUSE_nonpast", "まで")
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

        forms = ("plain", "adnom", "polite", "te", "cond", "stem", "nonpast", "directive", "naide")
        for frame in ("I", "T", "P", "S", "J"):
            for polarity in ("pos", "neg"):
                args = self._arguments(frame, polarity)
                for form in forms:
                    if (form == "stem" and polarity == "neg") or (
                        form == "naide" and polarity == "pos"
                    ):
                        continue
                    clause = f"CLAUSE_{form}"
                    pred = f"PRED_{frame}_{form}_{polarity}"
                    verb = f"VERB_{frame}_{form}_{polarity}"
                    add(clause, args, pred)
                    if frame != "J":
                        add(pred, verb)
                        add(verb, f"@V{frame}_{form}_{polarity}")
                        add(verb, f"VERB_{frame}_te_pos", f"@AUX_{form}_{polarity}")
                        add(verb, f"VERB_{frame}_stem_pos", f"@COMPOUND_{form}_{polarity}")
                        if polarity == "neg":
                            add(verb, f"VERB_{frame}_naide_neg", f"@AUX_{form}_pos")
                        if form == "polite":
                            if polarity == "pos":
                                add(verb, f"VERB_{frame}_te_pos", "@REQUEST")
                            else:
                                add(verb, f"VERB_{frame}_naide_neg", "@REQUEST")
                    if frame in ("I", "J") and form not in ("stem", "directive", "naide"):
                        if frame == "I":
                            add(pred, f"@A_{form}_{polarity}")
                            add(pred, "NP", f"@COP_{form}_{polarity}")
                        cop = "NA" if form == "adnom" else "COP"
                        na = "@NA" if frame == "I" else "@NA_STAT"
                        add(pred, na, f"@{cop}_{form}_{polarity}")
                        if polarity == "pos":
                            if frame == "I":
                                add(clause, args, "@SCALE_ADV", f"@A_{form}_{polarity}")
                            add(clause, args, "@SCALE_ADV", na, f"@{cop}_{form}_{polarity}")
                if frame in ("I", "J") and polarity == "pos":
                    if frame == "I":
                        add("CLAUSE_bare", args, "NP")
                    add("CLAUSE_bare", args, "@NA" if frame == "I" else "@NA_STAT")
