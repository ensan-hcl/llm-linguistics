from collections.abc import Callable

FRAME_SOURCE = """PLACEMENT = {"theme", "goal"}
TRANSFER = {"theme", "recipient"}
QUESTION = {"question"}


def realize(frame, sep=" ", **slots):
    if not frame <= slots.keys():
        raise ValueError("A selected slot has no realization.")
    return sep.join(slots.values())
"""

Edit = Callable[[dict[str, bytes], str, str, str], None]


def placement(files: dict[str, bytes], replace: Edit, productive: bool) -> None:
    en = "bilingual/english_rules.py"
    lex = "bilingual/english.py"
    ja = "bilingual/japanese.py"
    zh = "mandarin/grammar.py"
    for path, anchor in (
        (en, "from .frames import"),
        (ja, "from .frames import"),
        (zh, "from ..bilingual.polarity import"),
    ):
        replace(
            files,
            path,
            anchor,
            f"from ..frame_schema import PLACEMENT, TRANSFER, realize\n{anchor}",
        )

    replace(
        files,
        en,
        '    add("DOUBLE_TAIL", "OBJECT OBJECT AFTER_OBJECT")',
        """    add("DOUBLE_TAIL", realize(TRANSFER, recipient="OBJECT", theme="OBJECT",
                                  adjunct="AFTER_OBJECT"))""",
    )
    replace(
        files,
        zh,
        '    add("BA", "把 NP @VT @RES ASP", "把 NP @VT 在 @PLACE", "把 NP @VT 到 @PLACE")',
        """    add("BA", "把 NP @VT @RES ASP")
    for result in ("在 @PLACE", "到 @PLACE"):
        for aspect in ("", "ASP"):
            add("BA", realize(PLACEMENT, marker="把", theme="NP", verb="@VT",
                              goal=result, aspect=aspect))
    for direction in ("去", "来"):
        add("BA", realize(PLACEMENT, marker="把", theme="NP", verb="@VT",
                          goal="到 @PLACE", aspect=f"{direction} 了"))""",
    )
    replace(
        files,
        zh,
        """    add(
        "BA",
        "把 NP @VT 在 @PLACE ASP",
        "把 NP @VT 到 @PLACE ASP",
        "把 NP @VT 到 @PLACE 去 了",
        "把 NP @VT 到 @PLACE 来 了",
    )
""",
        "",
    )
    core_file = files[zh].decode()
    recipient = "RECIPIENT" if 'add("CORE", "给 RECIPIENT NP"' in core_file else "NP"
    if recipient == "NP" and '    add("CORE", "给 NP NP", "给 ASP NP NP")' not in core_file:
        recipient = "RECIPIENT"
    replace(
        files,
        zh,
        f'    add("CORE", "给 {recipient} NP", "给 ASP {recipient} NP")',
        f'''    for verb in ("给", "给 ASP"):
        add("CORE", realize(TRANSFER, verb=verb, recipient="{recipient}", theme="NP"))''',
    )
    replace(
        files,
        ja,
        '''        rf"{ANIMATE_ACTOR}を[^、。！？]{{1,12}}を{RECIPIENT_TRANSFER}"
        rf"|{ANIMATE_ACTOR}に(?:{ANIMATE_ACTOR})に[^、。！？]{{0,14}}を{RECIPIENT_TRANSFER}"''',
        """        realize(TRANSFER, "", recipient=rf"{ANIMATE_ACTOR}を",
                theme=r"[^、。！？]{1,12}を", predicate=RECIPIENT_TRANSFER)
        + "|"
        + realize(TRANSFER, "", recipient=rf"{ANIMATE_ACTOR}に(?:{ANIMATE_ACTOR})に",
                  theme=r"[^、。！？]{0,14}を", predicate=RECIPIENT_TRANSFER)""",
    )

    if not productive:
        return
    replace(
        files,
        en,
        '    "DOUBLE": "DOUBLE_TAIL",',
        '    "DOUBLE": "DOUBLE_TAIL",\n    "PLACEMENT": "PLACEMENT_TAIL",',
    )
    replace(
        files,
        en,
        '    "V": "STRANDED",',
        '    "DOUBLE": "TRANSFER_GAP",\n    "V": "STRANDED",',
    )
    replace(
        files,
        en,
        '    add("OBJECT_CONTROL_GAP_COMPLEMENT",',
        """    add("PLACEMENT_TAIL", realize(PLACEMENT, theme="OBJECT", goal="LOC_PP"))
    add("TRANSFER_GAP", realize(TRANSFER, recipient="OBJECT", theme="", adjunct="AFTER_OBJECT"))
    add("OBJECT_CONTROL_GAP_COMPLEMENT",""",
    )
    replace(
        files,
        lex,
        "            if token.lower() in MAKE_FORMS:",
        """            if token.lower() == "put":
                categories |= {f"PLACEMENT_{tag[2:]}" for tag in categories if tag.startswith("V_")}
            if token.lower() in MAKE_FORMS:""",
    )
    replace(
        files,
        ja,
        '    "RECIPIENT_ARGUMENT_CASE": re.compile(',
        """    "PLACEMENT_GOAL_CASE": re.compile(
        realize(PLACEMENT, "", theme=rf"(?:{JA_NOUN})を",
                goal=rf"{LOCATIVE_NOUN}[をと]", predicate=r"置(?:く|いた|かない)")
        + CASE_SELECTION_EDGE
    ),
    "RECIPIENT_ARGUMENT_CASE": re.compile(""",
    )
    replace(
        files,
        zh,
        '    add("PRED", "正 在 @PLACE CORE", "在 CORE")',
        """    for goal in ("在 LOCATIVE_NOMINAL", "到 LOCATIVE_NOMINAL"):
        for aspect in ("", "ASP"):
            add("BA", realize(PLACEMENT, marker="把", theme="NP", verb="@VT",
                              goal=goal, aspect=aspect))
    add("PRED", "正 在 @PLACE CORE", "在 CORE")""",
    )


def questions(files: dict[str, bytes], replace: Edit, productive: bool) -> None:
    en = "bilingual/english_rules.py"
    ja = "bilingual/japanese.py"
    zh = "mandarin/grammar.py"
    for path, anchor in (
        (en, "from .frames import"),
        (ja, "from .frames import"),
        (zh, "from ..bilingual.polarity import"),
    ):
        replace(files, path, anchor, f"from ..frame_schema import QUESTION, realize\n{anchor}")

    replace(
        files,
        en,
        '    add("POLAR_CONTENT", "EMBED", "@POLAR_C CLAUSE", "OBJECT POLAR_CONTENT")',
        """    add("POLAR_CONTENT", *(realize(QUESTION, question=clause)
                           for clause in ("EMBED", "@POLAR_C CLAUSE")), "OBJECT POLAR_CONTENT")""",
    )
    replace(
        files,
        zh,
        '    add("REPORT", "@VCOMP NP ALTERNATIVE", "@VCOMP ALTERNATIVE")',
        """    add("REPORT", *(realize(QUESTION, verb="@VCOMP", question=clause)
                    for clause in ("NP ALTERNATIVE", "ALTERNATIVE")))""",
    )
    replace(
        files,
        ja,
        '''        r"|かで(?=(?:説明し|確かめ|尋ね|聞(?:く|いた|き|か)))"
        r"|かが(?=聞(?:く|いた|かなかった|かない|きます))"
        rf"|かどう[をが](?={CONTENT_GOVERNOR})"''',
        """        + "|"
        + realize(QUESTION, "", question="かで",
                  selector=r"(?=(?:説明し|確かめ|尋ね|聞(?:く|いた|き|か)))")
        + "|"
        + realize(QUESTION, "", question="かが",
                  selector=r"(?=聞(?:く|いた|かなかった|かない|きます))")
        + rf"|かどう[をが](?={CONTENT_GOVERNOR})" """,
    )
    if not productive:
        return

    replace(
        files,
        zh,
        '    add("REPORT", "@VCOMP S")',
        """    add("REPORT", "@VCOMP S")
    add("WH_LOCATION", "在 哪儿", "在 哪里")
    for marker in ("", "的"):
        add("REPORT", realize(QUESTION, verb="问", question=f"NP WH_LOCATION PRED {marker}"))""",
    )
    replace(
        files,
        en,
        '    add("EMBED", "@WH_GAP GAP_CLAUSE", "@WH_ADJUNCT SIMPLE")',
        """    add("EMBED", "@WH_GAP GAP_CLAUSE", "@WH_ADJUNCT SIMPLE")
    add("EMBED", *(realize(QUESTION, question=f"@WH_SUBJECT PRED_{number}")
                   for number in ("third", "plural")))""",
    )
    replace(
        files,
        ja,
        '    "CAUSAL_JUNCTION": re.compile(',
        """    "MISPLACED_EMBEDDED_QUESTION_EDGE": re.compile(
        realize(QUESTION, "",
                question=rf"{QUESTION_CUE.pattern}[をがに]か(?:{FINITE_CLAUSE_END}|{ADNOMINAL_PAST})",
                selector=r"(?:尋ね|聞(?:く|いた|き|か))")
    ),
    "CAUSAL_JUNCTION": re.compile(""",
    )


def compiled_question(files: dict[str, bytes], replace: Edit) -> None:
    en = "bilingual/english_rules.py"
    ja = "bilingual/japanese.py"
    zh = "mandarin/grammar.py"
    replace(
        files,
        en,
        '    add("EMBED", "@WH_GAP GAP_CLAUSE", "@WH_ADJUNCT SIMPLE")',
        '    add("EMBED", "@WH_GAP GAP_CLAUSE", "@WH_ADJUNCT SIMPLE", '
        '"@WH_SUBJECT PRED_third", "@WH_SUBJECT PRED_plural")',
    )
    replace(
        files,
        zh,
        '    add("REPORT", "@VCOMP S")',
        '    add("REPORT", "@VCOMP S")\n'
        '    add("WH_LOCATION", "在 哪儿", "在 哪里")\n'
        '    add("REPORT", "问 NP WH_LOCATION PRED", "问 NP WH_LOCATION PRED 的")',
    )
    replace(
        files,
        ja,
        '        rf"|かどう[をが](?={CONTENT_GOVERNOR})"',
        '        rf"|かどう[をが](?={CONTENT_GOVERNOR})"\n'
        '        rf"|{QUESTION_CUE.pattern}[をがに]か(?:{FINITE_CLAUSE_END}|{ADNOMINAL_PAST})"\n'
        '        r"(?:尋ね|聞(?:く|いた|き|か))"',
    )


def compiled_placement(files: dict[str, bytes], replace: Edit) -> None:
    zh = "mandarin/grammar.py"
    en = "bilingual/english_rules.py"
    lex = "bilingual/english.py"
    ja = "bilingual/japanese.py"
    replace(
        files,
        zh,
        '    add("PRED", "正 在 @PLACE CORE", "在 CORE")',
        '    add("PRED", "正 在 @PLACE CORE", "在 CORE")\n'
        '    for marker in ("在", "到"):\n'
        '        for aspect in ("", "ASP"):\n'
        '            add("BA", f"把 NP @VT {marker} LOCATIVE_NOMINAL {aspect}")',
    )
    replace(
        files,
        en,
        '    "DOUBLE": "DOUBLE_TAIL",',
        '    "DOUBLE": "DOUBLE_TAIL",\n    "PLACEMENT": "PLACEMENT_TAIL",',
    )
    replace(
        files,
        en,
        '    "V": "STRANDED",',
        '    "DOUBLE": "TRANSFER_GAP",\n    "V": "STRANDED",',
    )
    replace(
        files,
        en,
        '    add("OBJECT_CONTROL_GAP_COMPLEMENT",',
        '    add("PLACEMENT_TAIL", "OBJECT LOC_PP")\n'
        '    add("TRANSFER_GAP", "OBJECT AFTER_OBJECT")\n'
        '    add("OBJECT_CONTROL_GAP_COMPLEMENT",',
    )
    replace(
        files,
        lex,
        "            if token.lower() in MAKE_FORMS:",
        '            if token.lower() == "put":\n'
        '                categories |= {f"PLACEMENT_{tag[2:]}" for tag in categories '
        'if tag.startswith("V_")}\n'
        "            if token.lower() in MAKE_FORMS:",
    )
    replace(
        files,
        ja,
        '    "RECIPIENT_ARGUMENT_CASE": re.compile(',
        '    "PLACEMENT_GOAL_CASE": re.compile(\n'
        '        rf"(?:{JA_NOUN})を{LOCATIVE_NOUN}[をと]置(?:く|いた|かない)" '
        "+ CASE_SELECTION_EDGE\n"
        "    ),\n"
        '    "RECIPIENT_ARGUMENT_CASE": re.compile(',
    )
