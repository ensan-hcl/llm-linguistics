from collections import defaultdict
from dataclasses import replace

from llm_linguistics.chart import first_characters, recognize

from .lexicon import PARTICLES, RECIPIENT_TRANSFER_VERBS, build_lexicon, verbs

TRANSITIVE = ("T", "H", "X", "K", "Q", "QH", "S")
MOTION = ("P", "D", "W", "G", "M")
INTRANSITIVE = ("I", "C", "L", "R", "E", "M", "G")
VERBAL_SOURCES = tuple(dict.fromkeys((*TRANSITIVE, *INTRANSITIVE, *MOTION)))


class Reference:
    frames = (
        "I",
        "T",
        "P",
        "D",
        "W",
        "G",
        "M",
        "H",
        "X",
        "K",
        "Q",
        "QH",
        "B",
        "BI",
        "F",
        "RES",
        "E",
        "E_EVENT",
        "R",
        "C",
        "L",
        "S",
        "A",
        "J",
    )

    def __init__(self, *, semantic_cases: bool = True):
        self.semantic_cases = semantic_cases
        legacy_frames = dict.fromkeys(RECIPIENT_TRANSFER_VERBS, "H") | {"降りる": "D"}
        self.lexicon = build_lexicon(
            replace(entry, frame=legacy_frames.get(entry.lemma, entry.frame)) for entry in verbs()
        )
        self.lexicon["N_LOC"] = self.lexicon["N_PLACE"] - self.lexicon["N_VEHICLE"]
        self.rules = defaultdict(list)
        self._argument_table: dict[tuple, str] = {}
        self._define_current()
        self.rules = dict(self.rules)
        used = {
            token[1:]
            for rules in self.rules.values()
            for rule in rules
            for token in rule
            if token.startswith("@")
        }
        self.lexicon = {key: words for key, words in self.lexicon.items() if key in used}
        self.first = first_characters(self.rules, self.lexicon)

    def add(self, lhs: str, *rhs: str) -> None:
        self.rules[lhs].append(rhs)

    @staticmethod
    def normalize(sentence: str) -> str:
        return sentence.strip().translate(str.maketrans("", "", "。、「」！？、 \n\t"))

    def segmentable(self, sentence: str) -> bool:
        """Lexical/morphological coverage without sequence constraints."""
        words = set().union(*self.lexicon.values())
        words.update(
            token
            for rules in self.rules.values()
            for rhs in rules
            for token in rhs
            if token not in self.rules and not token.startswith("@")
        )
        text = self.normalize(sentence)
        reachable = {0}
        for pos in range(len(text)):
            if pos in reachable:
                reachable.update(pos + len(word) for word in words if text.startswith(word, pos))
        return len(text) in reachable

    def accepts(self, sentence: str) -> bool:
        text = self.normalize(sentence)
        if recognize(text, self.rules, self.lexicon, first=self.first):
            return True
        if "、" in sentence:
            punctuated = "、".join(self.normalize(part) for part in sentence.split("、"))
            return recognize(punctuated, self.rules, self.lexicon, first=self.first)
        return False

    def _arguments(self, frame: str, polarity: str, *, controlled: bool = False) -> str:
        """Finite local case inventory; frames also restrict semantic roles."""
        args = f"ARGS_{frame}_{polarity}" + ("_CONTROL" if controlled else "")
        max_nom = 0 if controlled else 2 if frame in ("S", "A", "J", "C", "L", "F") else 1
        acc = (
            "ACC_PATH"
            if frame in ("P", "D", "W")
            else "ACC"
            if frame in ("T", "H", "X", "K", "Q", "QH", "S", "B", "RES")
            else None
        )
        neg = polarity == "neg"
        adjuncts = ["ARG", "DAT_TIME"]
        nom_type = "NOM"
        if frame in ("P", "D", "W", "G", "M"):
            nom_type = "NOM_MOBILE"
        elif frame == "E_EVENT":
            nom_type = "NOM_EVENT"
        elif frame in ("B", "BI"):
            nom_type = "NOM_RECIPIENT"
        if frame not in ("E", "E_EVENT", "RES"):
            adjuncts.append("LINK_TE")
        if frame not in ("G", "E", "E_EVENT", "RES"):
            adjuncts.append("LINK_NONVERBAL")
        if frame in ("Q", "QH"):
            adjuncts.append("QUOTE")
        if frame == "RES":
            adjuncts.append("RES_INST")
        elif frame != "E":
            adjuncts.append("INST")
        if frame not in ("G", "E", "RES"):
            adjuncts.append("LOC")
        if frame not in ("E", "E_EVENT", "R", "C", "L", "J", "W", "K", "B", "BI", "F", "RES"):
            adjuncts.append("GOAL")
            if frame not in MOTION:
                adjuncts.append("GOAL_RECIP")
            if frame != "D":
                adjuncts.append("GOAL_VEHICLE")
        if frame in ("G", "P", "D", "M"):
            adjuncts.append("PURPOSE")
        if frame in ("C", "H", "QH", "B", "BI", "F"):
            adjuncts.append("DAT_RECIP")
        elif frame == "X":
            adjuncts.extend(("DAT_RECIP", "DAT_PLACE"))
        elif frame == "RES":
            adjuncts.extend(("DAT_PLACE", "DAT_SURFACE"))
        elif frame not in ("J", "R", "W", "K"):
            adjuncts.extend(("DAT_RECIP", "DAT_OTHER"))
        if not self.semantic_cases:
            adjuncts = [
                "ARG",
                "INST",
                "GOAL",
                "LOC",
                "GOAL_VEHICLE",
                "PURPOSE",
                "DAT_RECIP",
                "DAT_OTHER",
                "DAT_TIME",
                "LINK_TE",
                "LINK_NONVERBAL",
                "QUOTE",
                "GOAL_RECIP",
                "DAT_SURFACE",
                "RES_INST",
            ]
            nom_type = "NOM"
            if acc is not None:
                acc = "ACC"

        signature = (
            max_nom,
            acc,
            neg,
            tuple(sorted(adjuncts)),
            nom_type,
            controlled,
            frame == "E_EVENT",
            frame in ("E", "E_EVENT"),
        )
        if signature in self._argument_table:
            return self._argument_table[signature]
        self._argument_table[signature] = args

        def state(nom: int, obj: int, locked: int) -> str:
            return f"{args}_{nom}_{obj}_{locked}"

        self.add(state(0, 0, 0))
        for nom in range(max_nom + 1):
            for obj in range(2 if acc else 1):
                for locked in range(2 if neg else 1):
                    here = state(nom, obj, locked)
                    if frame != "E_EVENT" or nom > 0:
                        self.add(args, here)
                    for adjunct in adjuncts:
                        self.add(here, here, adjunct)
                    if not locked and not controlled:
                        if nom == 0:
                            self.add(here, here, "TOPIC")
                        if nom < max_nom:
                            self.add(state(nom + 1, obj, locked), here, nom_type)
                            if obj == 0 and frame != "E_EVENT":
                                self.add(state(nom + 1, obj, locked), here, "COUNT_HUMAN")
                            if frame == "E_EVENT":
                                self.add(state(nom + 1, obj, locked), here, "TOPIC_EVENT")
                    if acc and obj == 0:
                        self.add(state(nom, 1, locked), here, acc)
                    if neg:
                        self.add(here, here, "NPI_FREE")
                        self.add(
                            state(nom, obj, 0 if frame in ("E", "E_EVENT") else 1),
                            here,
                            "NPI_INDEX",
                        )
        return args

    def _nominals(self) -> None:
        add = self.add
        # The semantic type is inherited from the nominal head.
        for kind in (
            "",
            "_PLACE",
            "_VEHICLE",
            "_LOC",
            "_OTHER",
            "_RECIPIENT",
            "_TIME",
            "_EVENT",
            "_PATH",
            "_MOBILE",
            "_HUMAN",
            "_SURFACE",
            "_INSTRUMENT",
            "_BOOK",
        ):
            np = f"NP_CORE{kind}"
            add(np, f"@N{kind}")
            add(np, "@DET", np)
            add(np, "NP_GENITIVE", "の", np)
            add(np, "COUNT_OTHER", "の", np)
            if kind == "_HUMAN":
                add(np, "COUNT_HUMAN", "の", np)
            if kind == "_BOOK":
                add(np, "COUNT_BOOK", "の", np)
            add(np, "@WH", "の", np)
            add(np, "CLAUSE_adnom", np)
            for coordinator in ("と", "や"):
                add(np, np, coordinator, np)
                add(np, np, coordinator, np, coordinator)
            for focus in ("だけ", "など"):
                add(np, np, focus)
            for case in ("に", "で", "へ", "から", "まで", "と"):
                add(np, "NP", case, "の", np)
        add("NP_CORE_PATH", "NP_CORE_PLACE", "の", "@N_BEFORE")
        add("NP_CORE_PATH", "NP_CORE_PLACE", "の", "@N_AFTER")
        add("NP_CORE", "NP_CORE_HUMAN")
        add("NP_CORE", "NP_CORE_BOOK")
        for kind in ("_MOBILE", "_RECIPIENT", "_OTHER"):
            add(f"NP_CORE{kind}", "NP_CORE_HUMAN")
        for kind in ("_MOBILE", "_OTHER"):
            add(f"NP_CORE{kind}", "NP_CORE_BOOK")
        add("NP_GENITIVE", "NP_CORE")
        add("NP_GENITIVE", "CLAUSE_adnom", "の")
        add("NP", "NP_CORE")
        add("NP", "COUNT")
        add("NP", "CLAUSE_adnom", "の")
        add("NP", "CLAUSE_nonpast", "@N_BEFORE")
        add("NP", "CLAUSE_past", "@N_AFTER")
        for relation in ("@N_BEFORE", "@N_AFTER"):
            add("NP", relation)
            add("NP", "NP", "の", relation)
            add("NP", "@DET", relation)
        add("COUNT", "COUNT_OTHER")
        add("COUNT", "COUNT_HUMAN")
        add("COUNT", "COUNT_BOOK")
        add("COUNT_BOOK", "@NUM", "@COUNTER_BOOK")
        add("COUNT_OTHER", "@NUM", "@COUNTER")
        add("COUNT_HUMAN", "@NUM", "@COUNTER_HUMAN")

    def _define_current(self) -> None:
        add = self.add
        for form in ("plain", "polite", "directive"):
            add("ROOT", f"CLAUSE_{form}")
            for particle in ("ね", "よ", "よね", "かな"):
                add("ROOT", f"CLAUSE_{form}", particle)
        add("ROOT", "QUESTION")
        add("ROOT", "CLAUSE_stem", "、", "ROOT")
        self._nominals()

        for particle in PARTICLES:
            if particle in ("に", "で", "へ", "へも", "へは"):
                continue
            category = {"が": "NOM", "は": "TOPIC", "には": "TOPIC"}.get(particle, "ARG")
            add(category, "NP", particle)
        for particle in ("が", "に", "で", "へ", "と", "から", "まで"):
            category = {
                "が": "NOM",
                "に": "DAT_OTHER",
                "で": "INST",
                "へ": "GOAL",
            }.get(particle, "ARG")
            add(category, "@WH", particle)
        add("DAT_TIME", "NP_CORE_TIME", "に")
        add("DAT_TIME", "CLAUSE_nonpast", "@N_BEFORE", "に")
        add("DAT_TIME", "CLAUSE_past", "@N_AFTER", "に")
        add("DAT_PLACE", "NP_CORE_PLACE", "に")
        add("DAT_SURFACE", "NP_CORE_SURFACE", "に")
        add("RES_INST", "NP_CORE_INSTRUMENT", "で")
        add("DAT_RECIP", "NP_CORE_RECIPIENT", "に")
        add("DAT_RECIP", "誰", "に")
        # For unrestricted frames the union covers all NP types. Restricted
        # frames license only the recipient subtype.
        add("DAT_OTHER", "NP", "に")
        add("LOC", "NP_CORE_LOC", "で")
        add("INST", "NP_CORE_OTHER", "で")
        add("INST", "NP_CORE_VEHICLE", "で")
        for marker in ("へ", "へも", "へは"):
            add("GOAL", "NP_CORE_LOC", marker)
            add("GOAL_RECIP", "NP_CORE_RECIPIENT", marker)
            add("GOAL_VEHICLE", "NP_CORE_VEHICLE", marker)
        add("NOM", "@WH", "も", "が")
        add("NOM_MOBILE", "NP_CORE_MOBILE", "が")
        add("NOM_MOBILE", "@WH", "が")
        add("NOM", "NP_CORE_HUMAN", "が", "COUNT_HUMAN")
        add("NOM_MOBILE", "NP_CORE_HUMAN", "が", "COUNT_HUMAN")
        add("NOM_EVENT", "NP_CORE_EVENT", "が")
        add("NOM_RECIPIENT", "NP_CORE_RECIPIENT", "が")
        add("NOM_RECIPIENT", "誰", "が")
        add("TOPIC_EVENT", "NP_CORE_EVENT", "は")
        add("ACC", "NP", "を")
        add("ACC", "@WH", "を")
        add("ACC", "NP_CORE_HUMAN", "を", "COUNT_HUMAN")
        add("ACC", "QUESTION", "を")
        add("ACC_PATH", "NP_CORE_PATH", "を")
        add("ACC_PATH", "@WH", "を")
        add("ARG", "@WH", "でも")
        add("ARG", "@ADV")
        add("ARG", "COUNT_OTHER")
        add("ARG", "COUNT_BOOK")
        add("ARG", "NP", "ながら")
        add("ARG", "@NA", "に")
        add("ARG", "@NA_STAT", "に")

        for form in ("adnom", "polite", "bare"):
            add("QUESTION", f"CLAUSE_{form}", "か")
            add("QUESTION", f"CLAUSE_{form}", "か", "どうか")
        add("ARG", "QUESTION")
        add("QUOTE", "QUESTION", "と")
        add("QUOTE", "CLAUSE_plain", "と")
        add("QUOTE", "CLAUSE_te", "と")
        add("ARG", "CLAUSE_nonpast", "と")
        add("CLAUSE_finite", "CLAUSE_nonpast")
        add("CLAUSE_finite", "CLAUSE_past")
        for conjunction in ("から", "けれど", "けど", "より", "よりも"):
            add("ARG", "CLAUSE_finite", conjunction)
        add("QUOTE", "CLAUSE_directive", "と")
        add("QUOTE", "CLAUSE_polite", "と")
        for conjunction in ("から", "けれど", "ので", "のに"):
            add("ARG", "CLAUSE_polite", conjunction)
        for conjunction in ("ように", "ので", "のに"):
            add("ARG", "CLAUSE_adnom", conjunction)
        for conjunction in ("ので", "のに"):
            add("ARG", "NP", "な", conjunction)
        add("ARG", "CLAUSE_nonpast", "まで")
        add("ARG", "CLAUSE_nonpast", "までに")
        add("LINK_TE", "CLAUSE_te_verbal")
        add("LINK_NONVERBAL", "CLAUSE_te_nonverbal")
        add("ARG", "CLAUSE_te", "から")
        add("ARG", "CLAUSE_te", "も")
        add("ARG", "CLAUSE_cond")
        add("ARG", "CLAUSE_controlled_stem", "ながら")
        add("PURPOSE", "CLAUSE_stem", "に")
        add("NPI_FREE", "@NPI_FREE")
        add("NPI_INDEX", "@NPI_INDEX")
        add("NPI_FREE", "NP", "しか")
        add("NPI_FREE", "CLAUSE_nonpast", "しか")
        for particle in ("に", "で", "へ", "から", "まで"):
            add("NPI_FREE", "NP", particle, "しか")

        forms = (
            "plain",
            "adnom",
            "polite",
            "te",
            "cond",
            "stem",
            "nonpast",
            "past",
            "directive",
            "naide",
        )
        for frame in self.frames:
            for polarity in ("pos", "neg"):
                args = self._arguments(frame, polarity)
                controlled_args = (
                    self._arguments(frame, polarity, controlled=True) if polarity == "pos" else None
                )
                for form in forms:
                    if (form == "stem" and polarity == "neg") or (
                        form == "naide" and polarity == "pos"
                    ):
                        continue
                    clause = f"CLAUSE_{form}"
                    pred = f"PRED_{frame}_{form}_{polarity}"
                    verb = f"VERB_{frame}_{form}_{polarity}"
                    add(clause, args, pred)
                    if frame not in ("A", "J", "E_EVENT"):
                        add(pred, verb)
                        if form == "te":
                            add("CLAUSE_te_verbal", args, pred)
                        add(verb, f"@V{frame}_{form}_{polarity}")
                        if form == "stem" and controlled_args is not None:
                            add("CLAUSE_controlled_stem", controlled_args, pred)
                        for focus in ((), ("は",), ("も",)):
                            add(verb, f"VERB_{frame}_te_pos", *focus, f"@AUX_{form}_{polarity}")
                        add(verb, f"VERB_{frame}_stem_pos", f"@COMPOUND_{form}_{polarity}")
                        add(verb, f"VERB_{frame}_te_pos", f"@AUX_PASS_{form}_{polarity}")
                        if frame in (*INTRANSITIVE, *MOTION):
                            add(verb, f"VERB_{frame}_stem_pos", f"@COMPOUND_I_{form}_{polarity}")
                        inputs = (
                            TRANSITIVE
                            if frame == "B"
                            else INTRANSITIVE
                            if frame == "BI"
                            else (frame,)
                            if frame in MOTION
                            else ()
                        )
                        for source in inputs:
                            add(verb, f"VERB_{source}_te_pos", f"@WISH_{form}_{polarity}")
                            add(verb, f"VERB_{source}_te_pos", f"@RECEIVE_{form}_{polarity}")
                            if polarity == "neg":
                                add(verb, f"VERB_{source}_naide_neg", f"@WISH_{form}_pos")
                        if frame == "F":
                            for source in VERBAL_SOURCES:
                                add(verb, f"VERB_{source}_stem_pos", f"@EASE_{form}_{polarity}")
                        if polarity == "neg":
                            add(verb, f"VERB_{frame}_naide_neg", f"@AUX_{form}_pos")
                        if form == "polite":
                            linkage = "te_pos" if polarity == "pos" else "naide_neg"
                            add(verb, f"VERB_{frame}_{linkage}", "@REQUEST")
                        if polarity == "neg" and form in ("plain", "polite"):
                            for linker in ("te_pos", "te_neg"):
                                add(verb, f"VERB_{frame}_{linker}", "は", f"@OBLIGATION_{form}")
                        if frame == "T":
                            for source in (*VERBAL_SOURCES, "B", "BI"):
                                add(verb, f"VERB_{source}_te_pos", f"@AUX_CAUS_{form}_{polarity}")
                        if frame == "E":
                            add(pred, f"@EXIST_{form}_{polarity}")
                        if frame == "RES":
                            for source in ("T", "H", "X", "K", "Q", "QH"):
                                add(verb, f"VERB_{source}_te_pos", f"@RESULT_{form}_{polarity}")
                    if frame == "E_EVENT":
                        add(pred, f"@EXIST_EVENT_{form}_{polarity}")
                    if frame in ("A", "J") and form not in ("stem", "directive", "naide"):
                        if form == "te":
                            add("CLAUSE_te_nonverbal", args, pred)
                        adjective = "A" if frame == "A" else "A_STAT"
                        add(pred, f"@{adjective}_{form}_{polarity}")
                        if frame == "A":
                            add(pred, "NP", f"@COP_{form}_{polarity}")
                        cop = "NA" if form == "adnom" else "COP"
                        na = "@NA" if frame == "A" else "@NA_STAT"
                        add(pred, na, f"@{cop}_{form}_{polarity}")
                        if polarity == "pos":
                            add(clause, args, "@SCALE_ADV", f"@{adjective}_{form}_{polarity}")
                            add(clause, args, "@SCALE_ADV", na, f"@{cop}_{form}_{polarity}")
                if frame in ("A", "J") and polarity == "pos":
                    if frame == "A":
                        add("CLAUSE_bare", args, "NP")
                    add("CLAUSE_bare", args, "@NA" if frame == "A" else "@NA_STAT")
