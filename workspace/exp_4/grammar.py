from collections import defaultdict

from llm_linguistics.chart import first_characters, index_lexicon, recognize

from .theory.lexicon import PARTICLES, build_lexicon, inflect, verb_forms

TRANSITIVE = ("T", "X", "K", "Q", "S")
MOTION = ("P", "D", "W", "G", "M")
INTRANSITIVE = ("I", "C", "L", "R", "E", "M", "G")
VERBAL_SOURCES = tuple(dict.fromkeys((*TRANSITIVE, *INTRANSITIVE, *MOTION)))
COUNT_INTERRUPTERS = {"DAT_TIME", "DAT_RECIP", "DAT_PLACE", "DAT_OTHER", "LOC", "INST", "GOAL"}
FRAMES = tuple(dict.fromkeys((*VERBAL_SOURCES, "B", "BI", "F", "RES", "E_EVENT", "A", "J")))
COUNTED_TYPES = ("HUMAN", "BOOK", "ANIMAL")
SUBJECT_COUNT_TYPES = ("HUMAN", "ANIMAL")
DOUBLE_NOMINATIVE = {"S", "A", "J", "C", "L", "F"}
NOMINATIVE_TYPE = {
    **dict.fromkeys(MOTION, "NOM_MOBILE"),
    "E_EVENT": "NOM_EVENT",
    "J": "NOM_STATIVE",
    **dict.fromkeys(("B", "BI"), "NOM_RECIPIENT"),
}
OBJECT_TYPE = {
    **dict.fromkeys(("P", "D", "W"), "ACC_PATH"),
    **dict.fromkeys((*TRANSITIVE, "B", "RES"), "ACC"),
}
NO_CLAUSE_LINK = {"E", "E_EVENT", "RES"}
NO_DIRECTIONAL_GOAL = {"E", "E_EVENT", "R", "C", "L", "J", "W", "K", "B", "BI", "F", "RES"}
ADJUNCT_EXCLUSIONS = {
    "LINK_TE": NO_CLAUSE_LINK | {"J"},
    "LINK_NONVERBAL": NO_CLAUSE_LINK | {"G"},
    "INST": {"E", "RES"},
    "LOC": {"G", "E", "RES"},
    "GOAL": NO_DIRECTIONAL_GOAL,
    "GOAL_RECIP": NO_DIRECTIONAL_GOAL.union(MOTION),
    "GOAL_VEHICLE": NO_DIRECTIONAL_GOAL | {"D"},
}
DATIVE_ADJUNCTS = {
    **dict.fromkeys(("C", "B", "BI", "F"), ("DAT_RECIP",)),
    **dict.fromkeys(("J", "R", "W", "K"), ()),
    "X": ("DAT_RECIP", "DAT_PLACE"),
    "RES": ("DAT_PLACE", "DAT_SURFACE"),
}


class Grammar:
    extra_nouns = {
        "買い物": (),
        "鉛筆": ("N_INSTRUMENT",),
        "壁": ("N_SURFACE",),
        "子": ("N_HUMAN", "N_RECIPIENT"),
    }
    extra_noun_classes = {"N_ANIMAL": {"犬", "猫", "鳥", "魚"}}
    extra_compounds = {"損ねる": "ichidan"}
    quote_frames = {"Q", "X"}
    adjunct_exclusions = ADJUNCT_EXCLUSIONS
    dative_adjuncts = DATIVE_ADJUNCTS
    nominative_types = NOMINATIVE_TYPE
    ordered_npi = True

    def __init__(self, *, semantic_cases: bool = True) -> None:
        self.semantic_cases = semantic_cases
        self.lexicon = build_lexicon()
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
        self.index_surfaces()

    def add(self, lhs: str, *rhs: str) -> None:
        self.rules[lhs].append(rhs)

    @staticmethod
    def normalize(sentence: str) -> str:
        return sentence.strip().translate(str.maketrans("", "", "。、「」！？、 \n\t"))

    def index_surfaces(self) -> None:
        self.lexical_index = index_lexicon(self.lexicon)
        words = set().union(*self.lexicon.values())
        words.update(
            symbol
            for alternatives in self.rules.values()
            for rhs in alternatives
            for symbol in rhs
            if symbol not in self.rules and not symbol.startswith("@")
        )
        self.surfaces = index_lexicon({"surface": words})["surface"]

    def segmentable(self, sentence: str) -> bool:
        text = self.normalize(sentence)
        reachable = {0}
        for position, character in enumerate(text):
            if position in reachable:
                reachable.update(
                    position + len(word)
                    for word in self.surfaces.get(character, ())
                    if text.startswith(word, position)
                )
        return len(text) in reachable

    def accepts(self, sentence: str) -> bool:
        text = self.normalize(sentence)
        if recognize(
            text, self.rules, self.lexicon, first=self.first, lexical_index=self.lexical_index
        ):
            return True
        if "、" in sentence:
            punctuated = "、".join(self.normalize(part) for part in sentence.split("、"))
            return recognize(
                punctuated,
                self.rules,
                self.lexicon,
                first=self.first,
                lexical_index=self.lexical_index,
            )
        return False

    def _arguments(self, frame: str, polarity: str, *, controlled: bool = False) -> str:
        """Finite local case inventory; frames also restrict semantic roles."""
        args = f"ARGS_{frame}_{polarity}" + ("_CONTROL" if controlled else "")
        max_nom = 0 if controlled else 1 + int(frame in DOUBLE_NOMINATIVE)
        acc = OBJECT_TYPE.get(frame)
        neg = polarity == "neg"
        locks_index = neg and self.ordered_npi and frame not in ("E", "E_EVENT")
        nom_type = self.nominative_types.get(frame, "NOM")
        adjuncts = [
            "ARG",
            "DAT_TIME",
            *(role for role, excluded in self.adjunct_exclusions.items() if frame not in excluded),
            *(("QUOTE",) if frame in self.quote_frames else ()),
            *(("RES_INST",) if frame == "RES" else ()),
            *(("PURPOSE",) if frame in {"G", "P", "D", "M"} else ()),
            *self.dative_adjuncts.get(frame, ("DAT_OTHER",)),
        ]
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
            nom_type if max_nom else None,
            frame == "E_EVENT",
            locks_index,
        )
        if signature in self._argument_table:
            return self._argument_table[signature]
        self._argument_table[signature] = args

        def state(nom: int, obj: int, locked: int) -> str:
            return f"{args}_{nom}_{obj}_{locked}"

        floating_count = f"{args}_FLOAT_COUNT"
        if not controlled and frame != "E_EVENT":
            between = f"{args}_COUNT_MODIFIERS"
            self.add(between)
            for modifier in ("@ADV", *sorted(COUNT_INTERRUPTERS.intersection(adjuncts))):
                self.add(between, between, modifier)
            for count_type in SUBJECT_COUNT_TYPES:
                count = f"COUNT_{count_type}"
                self.add(floating_count, between, count)
                for marker in ("が", "は"):
                    self.add(
                        floating_count, between, f"NP_CORE_{count_type}", marker, between, count
                    )
            self.add(state(1, 0, 0), floating_count)

        self.add(state(0, 0, 0))
        for nom in range(max_nom + 1):
            for obj in range(2 if acc else 1):
                for locked in range(2 if locks_index else 1):
                    here = state(nom, obj, locked)
                    if frame != "E_EVENT" or nom > 0:
                        self.add(args, here)
                    for adjunct in adjuncts:
                        self.add(here, here, adjunct)
                    if nom == 0 and not controlled:
                        self.add(here, here, "TOPIC_LEXICAL" if locked else "TOPIC")
                    if nom < max_nom and not locked:
                        self.add(state(nom + 1, obj, locked), here, nom_type)
                        if frame == "E_EVENT":
                            self.add(state(nom + 1, obj, locked), here, "TOPIC_EVENT")
                    if acc and obj == 0:
                        self.add(state(nom, 1, locked), here, acc)
                    if neg:
                        self.add(here, here, "NPI_FREE")
                        self.add(
                            state(nom, obj, int(locks_index)),
                            here,
                            "NPI_INDEX",
                        )
        return args

    def _nominals(self) -> None:
        add = self.add
        for prefix in (
            ("@DET",),
            ("NP_GENITIVE", "の"),
            ("COUNT_OTHER", "の"),
            ("@WH", "の"),
            ("CLAUSE_adnom",),
        ):
            add("NOMINAL_PREFIX", *prefix)
        for case in ("に", "で", "へ", "から", "まで", "と"):
            add("NOMINAL_PREFIX", "NP", case, "の")
        for focus in ("だけ", "など"):
            add("NOMINAL_FOCUS", focus)
        # The semantic type is inherited from the nominal head.
        for kind in (
            "",
            "_PLACE",
            "_VEHICLE",
            "_LOC",
            "_RECIPIENT",
            "_TIME",
            "_EVENT",
            "_PATH",
            "_MOBILE",
            "_HUMAN",
            "_SURFACE",
            "_INSTRUMENT",
            "_BOOK",
            "_ANIMAL",
        ):
            np = f"NP_CORE{kind}"
            add(np, f"@N{kind}")
            add(np, "NOMINAL_PREFIX", np)
            if kind.removeprefix("_") in COUNTED_TYPES:
                add(np, f"COUNT{kind}", "の", np)
            for coordinator in ("と", "や"):
                add(np, np, coordinator, np)
                add(np, np, coordinator, np, coordinator)
            add(np, np, "NOMINAL_FOCUS")
        for kind in ("", "_MOBILE", "_RECIPIENT"):
            types = SUBJECT_COUNT_TYPES if kind == "_RECIPIENT" else COUNTED_TYPES
            for count_type in types:
                add(f"NP_CORE{kind}", f"NP_CORE_{count_type}")
        add("NP_GENITIVE", "NP_CORE")
        add("NP_GENITIVE", "CLAUSE_adnom", "の")
        add("NP_LEXICAL", "@N")
        add("NP_LEXICAL", "@DET", "NP_LEXICAL")
        add("NP_LEXICAL", "NP_LEXICAL", "の", "NP_LEXICAL")
        for particle in ("は", "には"):
            add("TOPIC_LEXICAL", "NP_LEXICAL", particle)
        add("NP", "NP_CORE")
        add("NP", "COUNT")
        add("NP", "CLAUSE_adnom", "の")
        add("NP", "TEMPORAL_NP")
        for form, relation in (("nonpast", "@N_BEFORE"), ("past", "@N_AFTER")):
            add("NP_CORE_PATH", "NP_CORE_PLACE", "の", relation)
            for anchor in ((f"CLAUSE_{form}",), (), ("NP", "の"), ("@DET",)):
                add("TEMPORAL_NP", *anchor, relation)
        add("CARDINAL", "@NUM")
        add("CARDINAL", "DECIMAL")
        add("DECIMAL", "@DIGIT")
        add("DECIMAL", "@DIGIT", "DECIMAL")
        lower = "@KANJI_DIGIT"
        small = "KANJI_NUMBER_千"
        for unit in "十百千万億兆":
            current = f"KANJI_NUMBER_{unit}"
            add(current, lower)
            for prefix in (
                ((), ("@KANJI_DIGIT",)) if unit in "十百千" else ((), (small,), ("DECIMAL",))
            ):
                add(current, *prefix, unit)
                add(current, *prefix, unit, lower)
            lower = current
        add("CARDINAL", lower)
        for count_type, counter in (
            ("OTHER", "COUNTER"),
            ("HUMAN", "COUNTER_HUMAN"),
            ("BOOK", "COUNTER_BOOK"),
            ("ANIMAL", "COUNTER_ANIMAL"),
        ):
            count = f"COUNT_{count_type}"
            add("COUNT", count)
            add(count, "CARDINAL", f"@{counter}")
        add("COUNT_MEASURE", "CARDINAL", "@COUNTER_MEASURE")

    def _define_current(self) -> None:
        self.lexicon["DIGIT"] = set("0123456789０１２３４５６７８９")
        self.lexicon["KANJI_DIGIT"] = set("一二三四五六七八九")
        self.lexicon["NUM"].difference_update("一二三四五六七八九十百千万")
        self.lexicon["COUNTER_MEASURE"] = {"時間", "分", "秒", "日", "月", "年", "回"}
        self.lexicon["COUNTER_ANIMAL"] = {"匹", "羽"}
        self.lexicon["COUNTER"].difference_update(self.lexicon["COUNTER_ANIMAL"])
        for category, words in self.extra_noun_classes.items():
            self.lexicon[category] = words & self.lexicon["N"]
        for category in tuple(self.lexicon):
            prefix, _, form = category.partition("_")
            if prefix in ("VH", "VQH"):
                self.lexicon[f"VX_{form}"].update(self.lexicon.pop(category))
        for noun, extra_classes in self.extra_nouns.items():
            for category in ("N", "N_MOBILE", *extra_classes):
                self.lexicon[category].add(noun)
        for lemma, kind in self.extra_compounds.items():
            for form, words in verb_forms(inflect(lemma, kind)).items():
                self.lexicon.setdefault(f"COMPOUND_{form}", set()).update(words)
        for form, words in verb_forms(inflect("いる", "ichidan")).items():
            shortened = {word[1:] for word in words if len(word) > 1 and word.startswith("い")}
            self.lexicon.setdefault(f"AUX_{form}", set()).update(shortened)

        add = self.add
        for form in ("plain", "polite", "directive"):
            add("ROOT", f"CLAUSE_{form}")
            for particle in ("ね", "よ", "よね", "かな"):
                add("ROOT", f"CLAUSE_{form}", particle)
        add("ROOT", "QUESTION")
        add("ROOT", "CLAUSE_adnom", "の")
        for form in ("stem", "te"):
            add("ROOT", f"CLAUSE_{form}", "、", "ROOT")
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
        for particle in ("に", "で"):
            add("DAT_TIME", "TEMPORAL_NP", particle)
        add("DAT_PLACE", "NP_CORE_PLACE", "に")
        add("DAT_SURFACE", "NP_CORE_SURFACE", "に")
        add("RES_INST", "NP_CORE_INSTRUMENT", "で")
        add("DAT_RECIP", "NP_CORE_RECIPIENT", "に")
        add("DAT_RECIP", "誰", "に")
        # For unrestricted frames the union covers all NP types. Restricted
        # frames license only the recipient subtype.
        add("DAT_OTHER", "NP", "に")
        add("LOC", "NP_CORE_LOC", "で")
        add("INST", "NP_CORE_MOBILE", "で")
        for marker in ("へ", "へも", "へは"):
            add("GOAL", "NP_CORE_LOC", marker)
            add("GOAL_RECIP", "NP_CORE_RECIPIENT", marker)
            add("GOAL_VEHICLE", "NP_CORE_VEHICLE", marker)
        add("NOM", "@WH", "も", "が")
        for link in ((), ("LINK_TE",)):
            add("NOM_STATIVE", *link, "NOM")
        add("NOM_MOBILE", "NP_CORE_MOBILE", "が")
        add("NOM_MOBILE", "@WH", "が")
        add("NOM_EVENT", "NP_CORE_EVENT", "が")
        add("NOM_RECIPIENT", "NP_CORE_RECIPIENT", "が")
        add("NOM_RECIPIENT", "誰", "が")
        add("TOPIC_EVENT", "NP_CORE_EVENT", "は")
        add("ACC", "NP", "を")
        add("ACC", "@WH", "を")
        for head, count in (
            ("NP_CORE_HUMAN", "COUNT_HUMAN"),
            ("NP_CORE_BOOK", "COUNT_BOOK"),
            ("NP_CORE_ANIMAL", "COUNT_ANIMAL"),
            ("NP", "COUNT_OTHER"),
        ):
            add("ACC", head, "を", count)
        add("ACC", "QUESTION", "を")
        add("ACC_PATH", "NP_CORE_PATH", "を")
        add("ACC_PATH", "@WH", "を")
        add("ARG", "@WH", "でも")
        add("ARG", "@ADV")
        add("ARG", "COUNT_MEASURE")
        add("ARG", "NP", "ながら")
        add("ARG", "@NA", "に")
        add("ARG", "@NA_STAT", "に")

        for form in ("adnom", "polite", "bare"):
            add("QUESTION", f"CLAUSE_{form}", "か")
            add("QUESTION", f"CLAUSE_{form}", "か", "どうか")
        add("ARG", "QUESTION")
        for input_clause in (
            "QUESTION",
            "CLAUSE_plain",
            "CLAUSE_te",
            "CLAUSE_directive",
            "CLAUSE_polite",
        ):
            add("QUOTE", input_clause, "と")
        add("ARG", "CLAUSE_nonpast", "と")
        add("CLAUSE_finite", "CLAUSE_nonpast")
        add("CLAUSE_finite", "CLAUSE_past")
        add("HEARSAY", "CLAUSE_finite", "そう")
        add("ROOT", "HEARSAY")
        for output_clause, copula in (
            ("plain", "だ"),
            ("polite", "です"),
            ("te_nonverbal", "で"),
        ):
            add(f"CLAUSE_{output_clause}", "HEARSAY", copula)
        for conjunction in ("から", "けれど", "けど", "より", "よりも"):
            add("ARG", "CLAUSE_finite", conjunction)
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
        for source in ("verbal", "nonverbal"):
            add("CLAUSE_te", f"CLAUSE_te_{source}")
        for form in ("nonpast", "past"):
            for output in (form, "adnom"):
                add(f"CLAUSE_{output}", f"CLAUSE_verbal_{form}")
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
            "polite",
            "te",
            "cond",
            "stem",
            "nonpast",
            "past",
            "directive",
            "naide",
        )
        appearance_copulas = {
            "adnom": "NA_adnom",
            **{form: f"COP_{form}" for form in ("plain", "polite", "cond", "nonpast", "past")},
            "te_nonverbal": "COP_te",
        }
        for frame in FRAMES:
            nominal_predicate = frame in ("A", "J")
            verbal_predicate = not nominal_predicate and frame != "E_EVENT"
            stem = f"VERB_{frame}_stem_pos"
            compounds = (
                ("COMPOUND", "COMPOUND_I") if frame in (*INTRANSITIVE, *MOTION) else ("COMPOUND",)
            )
            for polarity in ("pos", "neg"):
                args = self._arguments(frame, polarity)
                controlled_args = (
                    self._arguments(frame, polarity, controlled=True) if polarity == "pos" else None
                )
                if verbal_predicate:
                    appearance = f"APPEARANCE_{frame}"
                    if polarity == "pos":
                        for source in (stem, f"VERB_{frame}_te_pos"):
                            add(appearance, source, "そう")
                        add("ROOT", args, appearance)
                    for projection, copula in appearance_copulas.items():
                        add(f"CLAUSE_{projection}", args, appearance, f"@{copula}_{polarity}")
                for form in (*forms, "adnom") if nominal_predicate else forms:
                    if (form == "stem" and polarity == "neg") or (
                        form == "naide" and polarity == "pos"
                    ):
                        continue
                    clause = f"CLAUSE_{form}"
                    verb = f"VERB_{frame}_{form}_{polarity}"
                    pred = (
                        f"PRED_{frame}_{form}_{polarity}"
                        if not verbal_predicate or frame == "E"
                        else verb
                    )
                    if form == "te" and frame != "E_EVENT":
                        form_clause = (
                            "CLAUSE_te_verbal" if verbal_predicate else "CLAUSE_te_nonverbal"
                        )
                    elif form in ("nonpast", "past") and not nominal_predicate:
                        form_clause = f"CLAUSE_verbal_{form}"
                    else:
                        form_clause = clause
                    add(form_clause, args, pred)
                    if verbal_predicate:
                        if frame == "E":
                            add(pred, verb)
                        add(verb, f"@V{frame}_{form}_{polarity}")
                        if form == "stem" and controlled_args is not None:
                            add("CLAUSE_controlled_stem", controlled_args, pred)
                        for focus in ((), ("は",), ("も",)):
                            add(verb, f"VERB_{frame}_te_pos", *focus, f"@AUX_{form}_{polarity}")
                        for compound in compounds:
                            add(verb, stem, f"@{compound}_{form}_{polarity}")
                        add(verb, f"VERB_{frame}_te_pos", f"@AUX_PASS_{form}_{polarity}")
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
                            for source in ("T", "X", "K", "Q"):
                                add(verb, f"VERB_{source}_te_pos", f"@RESULT_{form}_{polarity}")
                    if frame == "E_EVENT":
                        add(pred, f"@EXIST_EVENT_{form}_{polarity}")
                    if nominal_predicate and form not in ("stem", "directive", "naide"):
                        adjective = "A" if frame == "A" else "A_STAT"
                        if frame == "A":
                            add(pred, "NP", f"@COP_{form}_{polarity}")
                        cop = "NA" if form == "adnom" else "COP"
                        na = "@NA" if frame == "A" else "@NA_STAT"
                        for descriptor in (
                            (f"@{adjective}_{form}_{polarity}",),
                            (na, f"@{cop}_{form}_{polarity}"),
                        ):
                            add(pred, *descriptor)
                            if polarity == "pos":
                                add(clause, args, "@SCALE_ADV", *descriptor)
                if nominal_predicate and polarity == "pos":
                    if frame == "A":
                        add("CLAUSE_bare", args, "NP")
                    add("CLAUSE_bare", args, "@NA" if frame == "A" else "@NA_STAT")
