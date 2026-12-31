from collections.abc import Collection
from pprint import pformat

from .archive import MODEL
from .frames import FRAME_SOURCE, compiled_placement, compiled_question, placement, questions

# Alternatives within each tuple are surface realizations of the same constraint.
VETOES = {
    "determiner_stack": {
        "en": r"\b(?:a the|the a|this these|that those|those that|these this)\b",
        "ja": r"(?:このこの|そのその|あのあの|どのどの)(?=[一-龯ァ-ヿ])",
        "zh": r"(?:这这|那那|哪哪)(?=[一两三四五二几本份封张])",
    },
    "marker_stack": {
        "en": r"\b(?:of of|by by|to to|than than)\b",
        "ja": r"[一-龯ぁ-んァ-ヿ](?:をを|がが|にに|へへ|をは)(?=[一-龯ぁ-んァ-ヿ])",
        "zh": r"(?:的的|吗吗|呢吗|吗呢)$|的的(?=[书报告信照片学生老师])",
    },
    "double_theme": {
        "en": r"\b(?:give|gave|send|sent|showed|show) to [A-Z]\w* the\b",
        "ja": r"(?:[一-龯ァ-ヿー]{1,8}を){2}(?:渡[さしす]|与[え]|見せ|送[らりるっ])",
        "zh": r"把(?:给|送|放)(?:他|她|我|小[王李陈张林赵周])",
    },
    "double_subject": {
        "en": r"^(?:The|the) \w+s (?:he|she|it) (?:has|is|was)\b",
        "ja": r"^[一-龯ァ-ヿー]{1,8}が[一-龯ァ-ヿー]{1,8}が[^「、。]{1,12}を"
        r"(?:片づけ|見つけ|整理し|見せ|渡[しす])",
        "zh": r"^(?:小[王李陈张林赵周]){2}(?:把|给|整理|找|看到)",
    },
    "embedded_question_order": {
        "en": r"\b(?:wondered|asked|knew) (?:what|where|who|when) "
        r"(?:did|does|do) (?:he|she|they|we|[A-Z]\w*)\b",
        "ja": r"(?:何|誰|どこ)(?:を|が|に)か(?:読んだ|見た|行った|来た)(?:尋ね|聞|知)",
        "zh": r"(?:问|知道|告诉).{1,12}(?:哪儿|哪里|什么|为什么)吗(?=[^，。？！]{1,10}$)",
    },
    "stray_relative_marker": {
        "en": r"\bthat (?:he|she|they|[A-Z]\w*) (?:found|read|wrote) it[.?!]?$",
        "ja": r"(?:た|る)を(?:本|写真|報告書|手紙)(?:読|見|書|見せ)",
        "zh": r"(?:写|找到|看完|整理)的的",
    },
    "negative_focus": {
        "en": r"\b(?:has|have|had) (?:shown|given|seen|read) never\b",
        "ja": r"(?:一[冊通枚]|ひと[つり])も(?:見せた|読んだ|受け取った)(?:[。？！]?$)",
        "zh": r"一点儿?也(?:看了|写了|找到了|喜欢)(?:[^，。?!？！]*)$",
    },
    "duplicated_inflection": {
        "en": r"\b(?:has|have|had) (?:show|give|see|take|write) (?:the|a|him|her|[A-Z]\w*)\b",
        "ja": r"(?:読んだ|見た|書いた|渡した|探した|片づけた)ま(?:す|した|せん)",
        "zh": r"(?:整理|看|写|找|检查|读)(?:过着|着过|了了)",
    },
    "result_order": {
        "en": r"\b(?:have|has) finished (?:read|write|look) the\b",
        "ja": r"(?:を|は)終え(?:読み|書き|探し|見)た",
        "zh": r"(?:昨天|今天|刚才)完(?:看|找|写|读|整理)(?:了|过)",
    },
    "case_role_order": {
        "en": r"\b(?:did|does|do) (?:he|she|[A-Z]\w*) to (?:read|give|see)\b",
        "ja": r"[一-龯ァ-ヿー](?:をは|へを|にを)(?:[一-龯ァ-ヿー]{1,8})(?:渡|見|読|書)",
        "zh": r"把[^，。？！]{0,8}(?:放|放在)在(?:桌|图书馆|教室|办公室)",
    },
    "polar_interrogative_stack": {
        "en": r"^(?:Which|What) [a-z]+ (?:he|she|[A-Z]\w*) did(?: give| read| show| write)\b",
        "ja": r"(?:どの|どんな)[一-龯ァ-ヿー]{1,8}をを",
        "zh": r"(?:呢吗|吗呢|吧吗)(?:[。？！?!])?$",
    },
    "aspect_placement": {
        "en": r"\b(?:is|are|was|were) (?:read|write|give|show) (?:a|an|the|his|her)\b",
        "ja": r"[一-龯][ぁ-ん]{0,4}(?:終える|終えた)(?:読み|書き|探し)(?:た|ます)",
        "zh": r"(?:已经|还没|没有|正在)过(?:看|写|整理|查|读)",
    },
    "ongoing_perfect_conflict": {
        "en": r"\b(?:is|was|are|were) [^;,.!?]{0,20}already (?:ate|went|arrived)\b",
        "ja": r"(?:今|現在)[^、。！？]{0,18}(?:終わった|書いた|読んだ)てい(?:る|た)",
        "zh": r"(?:正在|正)[^，。？！]{0,16}(?:整理|看|写|读|找)完过",
    },
    "goal_result_location": {
        "en": r"\b(?:why|when) (?:was|were) [^,.;?]{0,25} (?:arrive|depart)\b",
        "ja": r"(?:どこ|なぜ)[^、。！？]{0,18}(?:にで|でに)(?:着いた|到着した|戻った)",
        "zh": r"为什么在(?:学校|诊所|办公室|图书馆|厨房|会议室|仓库|车站|邮局|教室)"
        r"(?:到达|回来|出发)(?:了)?[。？！?!]?$",
    },
}

MANDARIN = {
    "typed_demo": (
        (
            "NP",
            "@DEM @CL @N",
            tuple(f"@DEM {classifier} @N_{classifier}" for classifier in "份封幅张件把本个只位"),
        ),
    ),
    "typed_ellipsis": (
        ("NP", "@DEM @CL", tuple(f"@DEM {classifier}" for classifier in "份封幅张件把本个只位")),
    ),
    "numeral_topic": (("TOPIC", "", ("@T ，",)),),
    "resultative": (("CORE", "", ("VT 在 @PLACE", "VT 到 @PLACE", "VT NP 在 @PLACE")),),
    "relative_aspect": (("REL", "", ("VT NP", "NP 给 NP @VT", "NP @T HEADLESS_PRED")),),
    "selected_complement": (("REPORT", "", ("@VCOMP NP @WHADV PRED",)),),
    "directional_ba": (("BA", "", ("把 NP VT 到 @PLACE", "把 NP VT 在 @PLACE")),),
    "embedded_np_head": (("NP", "", ("NP 的 NP",)),),
    "place_nominal": (("NP", "", ("@PLACE 里 的 NBAR", "@PLACE 外面 的 NBAR")),),
    "recipient_aspect": (("CORE", "", ("给 NP VT NP", "给 NP VT")),),
    "qualifying_predicate": (("CORE", "", ("VT 得 DEGREE_STATE", "VI 得 DEGREE_STATE")),),
    "double_polarity": (("ROOT", "", ("NP @MOD ALTERNATIVE",)),),
    "possessor_location": (
        ("LOCATIVE", "", ("@NAME @PLACE", "@HUMAN_NOUN @PLACE")),
        ("CLAUSE_MODIFIER", "", ("在 LOCATIVE",)),
    ),
    "recipient_selection": (
        ("RECIPIENT", "", ("@NAME", "@HUMAN_NOUN", "@DEM @HUMAN_NOUN")),
        ("CORE", "给 NP NP", ("给 RECIPIENT NP",)),
        ("CORE", "给 ASP NP NP", ("给 ASP RECIPIENT NP",)),
    ),
    "demonstrative_number": (("NP", "", ("@DEM @NUM @N",)),),
    "privative_modifier": (("MODIFIER", "", ("没 NP", "没有 NP", "没 @NAME", "没有 @NAME")),),
    "polar_auxiliary": (
        ("CLAUSE_MODIFIER", "", ("有没", "有没有")),
        ("ROOT", "", ("有没有 NP", "NP 有没 @VT NP")),
    ),
    "limited_duration": (),
}

ENGLISH = {
    "wh_content": (("EMBED", "", ("@WH_ADJUNCT GAP_CLAUSE",)),),
    "subordinate_apposition": (("OBJECT", "", ("NP_SG @COMMA NP_SG",)),),
    "result_predicative": (("RESULT_STATE", "", ("@RESULT_ADJ AFTER_OBJECT",)),),
    "ordered_temporal": (("ROOT", "", ("@CLAUSE_ADVERB @COMMA ROOT",)),),
    "minor_ellipsis": (("QUESTION", "", ("@WH_SUBJECT @ADVERB PRED_third",)),),
}


# Later families include generalizations from the fixed-corpus error audit.
OPTIONS = {
    "nominal": (
        "nominal_schema",
        "typed_demo",
        "demonstrative_number",
        "determiner_stack",
        "typed_ellipsis",
        "embedded_np_head",
        "place_nominal",
    ),
    "argument": (
        "argument_schema",
        "double_theme",
        "recipient_selection",
        "possessor_location",
        "directional_ba",
        "case_role_order",
        "placement_frame",
        "placement_frame_productive",
    ),
    "question": (
        "goal_result_location",
        "embedded_question_order",
        "question_schema",
        "selected_complement",
        "selection_frame",
        "selection_frame_productive",
        "double_polarity",
    ),
    "relative": (
        "privative_modifier",
        "marker_stack",
        "relative_schema",
        "relative_aspect",
        "stray_relative_marker",
        "subordinate_apposition",
    ),
    "negation": (
        "scope_pipeline",
        "polar_auxiliary",
        "negative_focus",
        "clause_schema",
        "aspect_placement",
        "qualifying_predicate",
        "polar_interrogative_stack",
    ),
    "predication": (
        "limited_duration",
        "ongoing_perfect_conflict",
        "compact_chart_actions",
        "predicate_schema",
        "duplicated_inflection",
        "resultative",
        "result_order",
        "result_predicative",
        "numeral_topic",
        "ordered_temporal",
        "minor_ellipsis",
    ),
}

RUNTIME = """import re
from functools import cache


def slots(parts, sep=" "):
    return sep.join(part for part in parts if part)


@cache
def veto(language):
    return tuple(re.compile(pattern, re.IGNORECASE) for pattern in VETOES.get(language, ()))


def blocks(language, text):
    return any(rule.search(text) for rule in veto(language))
"""


def replace(files: dict[str, bytes], path: str, old: str, new: str) -> None:
    text = files[path].decode()
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence in {path}: {old!r}")
    files[path] = text.replace(old, new).encode()


def base_files() -> dict[str, bytes]:
    return {
        path.relative_to(MODEL).as_posix(): path.read_bytes()
        for path in sorted(MODEL.rglob("*"))
        if path.is_file()
        and path.suffix in {".py", ".bin"}
        and path.name not in {"fingerprints.py", "filter_repair.py"}
    }


def shared_slots(files: dict[str, bytes], selected: Collection[str]) -> None:
    en = "bilingual/english_rules.py"
    ja = "bilingual/japanese.py"
    zh = "mandarin/grammar.py"
    modules = {
        en: "from .frames import",
        ja: "from .frames import",
        zh: "from ..bilingual.polarity import",
    }
    profiles = {
        "nominal_schema": (
            (en, 'f"@COMPOUND_MODIFIER {noun}"', 'slots(("@COMPOUND_MODIFIER", noun))'),
            (zh, 'f"@NUM {cl} @N_{cl}"', 'slots(("@NUM", cl, f"@N_{cl}"))'),
            (
                ja,
                'rf"{JA_NUMBER}(?P<counter>[{JA_COUNTER}])の(?P<head>{JA_NOUN})(?=',
                'slots((JA_NUMBER, rf"(?P<counter>[{JA_COUNTER}])", "の", '
                'rf"(?P<head>{JA_NOUN})"), "") + r"(?=',
            ),
        ),
        "argument_schema": (
            (
                en,
                'add("DOUBLE_TAIL", "OBJECT OBJECT AFTER_OBJECT")',
                'add("DOUBLE_TAIL", slots(("OBJECT", "OBJECT", "AFTER_OBJECT")))',
            ),
            (
                zh,
                'add("CORE", "给 NP NP", "给 ASP NP NP")',
                'add("CORE", *(slots(("给", aspect, "NP", "NP")) for aspect in ("", "ASP")))',
            ),
            (
                ja,
                'rf"(?P<head>{JA_NOUN})(?P<case>[がをは])(?:{FLOATING_ADJUNCT}){{0,2}}"',
                'slots((rf"(?P<head>{JA_NOUN})", r"(?P<case>[がをは])", '
                'rf"(?:{FLOATING_ADJUNCT}){{0,2}}"), "") +',
            ),
        ),
        "question_schema": (
            (en, '"@WH_GAP INV_GAP",', 'slots(("@WH_GAP", "INV_GAP")),'),
            (zh, 'add("ROOT", "NP @WHADV PRED")', 'add("ROOT", slots(("NP", "@WHADV", "PRED")))'),
        ),
        "relative_schema": (
            (en, 'f"{noun} @REL_OBJECT GAP_CLAUSE"', 'slots((noun, "@REL_OBJECT", "GAP_CLAUSE"))'),
            (zh, '"MODIFIER 的 @N"', 'slots(("MODIFIER", "的", "@N"))'),
        ),
        "clause_schema": (
            (
                en,
                '"@DECLARATIVE_C CLAUSE", "EMBED", "OBJECT CONTENT"',
                'slots(("@DECLARATIVE_C", "CLAUSE")), "EMBED", "OBJECT CONTENT"',
            ),
            (zh, 'add("REPORT", "@VCOMP S")', 'add("REPORT", slots(("@VCOMP", "S")))'),
        ),
        "predicate_schema": (
            (
                en,
                'f"@{lexical_kind}_{form} {complement}"',
                'slots((f"@{lexical_kind}_{form}", complement))',
            ),
            (
                zh,
                'add("VT", "@VT", "@VT @RES", "@VT ASP", "@VT @RES ASP")',
                'add("VT", *(slots(("@VT", res, asp)) for res in ("", "@RES") '
                'for asp in ("", "ASP")))',
            ),
        ),
    }
    imported = set()
    for name in sorted(selected & profiles.keys()):
        for path, old, new in profiles[name]:
            if path not in imported:
                anchor = modules[path]
                replace(files, path, anchor, f"from ..construction import slots\n{anchor}")
                imported.add(path)
            replace(files, path, old, new)


def shared_scope_pipeline(files: dict[str, bytes]) -> None:
    replace(
        files,
        "bilingual/polarity.py",
        """def licenses_polarity(text: str) -> bool:
    requirements = japanese_requirements(text) if is_japanese(text) else english_requirements(text)
    return is_licensed(requirements)""",
        """def polarity_requirements(text: str):
    return japanese_requirements(text) if is_japanese(text) else english_requirements(text)""",
    )
    replace(
        files,
        "mandarin/grammar.py",
        "from ..bilingual.polarity import License, is_licensed",
        "from ..bilingual.polarity import License",
    )
    replace(
        files,
        "mandarin/grammar.py",
        """    surface = text.strip().rstrip("。？！?!")
    if not surface or not is_licensed(question_requirements(surface)):
        return False
    rules, first = chart()
    return recognize(surface, rules, LEXICON, "ROOT", first, LEXICAL_INDEX)""",
        """    rules, first = chart()
    return bool(text) and recognize(text, rules, LEXICON, "ROOT", first, LEXICAL_INDEX)""",
    )
    replace(
        files,
        "separate.py",
        "from .bilingual.polarity import licenses_polarity",
        "from .bilingual.polarity import is_licensed, polarity_requirements",
    )
    replace(
        files,
        "separate.py",
        "from .mandarin.grammar import structural",
        "from .mandarin.grammar import question_requirements, structural",
    )
    replace(
        files,
        "separate.py",
        """        if self.language == "zh":
            return structural(text)
        return licenses_frames(text) and licenses_polarity(text) and self.parser.accepts(text)""",
        """        if self.language == "zh":
            text = text.strip().rstrip("。？！?!")
            requirements, parse = question_requirements, structural
        else:
            if not licenses_frames(text):
                return False
            requirements, parse = polarity_requirements, self.parser.accepts
        return is_licensed(requirements(text)) and parse(text)""",
    )


def compact_chart_actions(files: dict[str, bytes], choices: set[str]) -> set[str]:
    path = "mandarin/grammar.py"
    folded = choices & {"recipient_selection", "possessor_location", "privative_modifier"}
    if "recipient_selection" in folded:
        replace(
            files,
            path,
            '    add("CORE", "给 NP NP", "给 ASP NP NP")',
            '    add("RECIPIENT", "@NAME", "@N_位", "@DEM @N_位")\n'
            '    add("CORE", "给 RECIPIENT NP", "给 ASP RECIPIENT NP")',
        )
    if "possessor_location" in folded:
        replace(
            files,
            path,
            '    add("PRED", "在 LOCATIVE_NOMINAL PRED")',
            '    add("PRED", "在 LOCATIVE_NOMINAL PRED")\n'
            '    add("CLAUSE_MODIFIER", "在 @NAME @PLACE", "在 @N_位 @PLACE")',
        )
    if "privative_modifier" in folded:
        replace(
            files,
            path,
            '    add("MODIFIER", "NP", "@A", "REL")',
            '    add("MODIFIER", "NP", "@A", "REL", "没 NP", "没有 NP")',
        )
    return choices - folded


def compile_model(selected: Collection[str]) -> dict[str, bytes]:
    files = base_files()
    choices = set(selected)
    shared_slots(files, choices)
    if "scope_pipeline" in choices:
        shared_scope_pipeline(files)
    has_slots = any(option.endswith("_schema") for option in choices)
    vetoes: dict[str, list[str]] = {}
    for name in sorted(choices & VETOES.keys()):
        for language, pattern in VETOES[name].items():
            vetoes.setdefault(language, []).append(pattern)
    if has_slots or vetoes:
        slot_start = RUNTIME.index("def slots")
        veto_start = RUNTIME.index("@cache")
        source = RUNTIME[slot_start:veto_start] if has_slots else ""
        if vetoes:
            source = (
                RUNTIME[:slot_start]
                + f"VETOES = {pformat(vetoes)}\n\n"
                + source
                + RUNTIME[veto_start:]
            )
            replace(
                files,
                "separate.py",
                "from .repairs import",
                "from .construction import blocks\nfrom .repairs import",
            )
            replace(
                files,
                "separate.py",
                '        if self.language == "zh":',
                "        if blocks(self.language, text):\n            return False\n"
                '        if self.language == "zh":',
            )
        files["construction.py"] = source.encode()
    mandarin = "mandarin/grammar.py"
    if "compact_chart_actions" in choices:
        choices = compact_chart_actions(files, choices)
    if choices & {"possessor_location", "recipient_selection"}:
        replace(
            files,
            mandarin,
            '    "NAME": NAMES,',
            '    "NAME": NAMES,\n    "HUMAN_NOUN": PEOPLE,',
        )
    if "limited_duration" in choices:
        replace(
            files,
            mandarin,
            '{"回来", "出发", "到达", "出现"}',
            '{"回来", "出发", "到达", "出现", "离开"}',
        )
    for options, path, end in (
        (
            MANDARIN,
            "mandarin/grammar.py",
            "    return (dict(rules), first_characters(rules, LEXICON))",
        ),
        (ENGLISH, "bilingual/english_rules.py", "    typed_subjects(rules)"),
    ):
        actions = []
        for name in sorted(choices & options.keys()):
            for head, old, new in options[name]:
                if old:
                    actions.append(f"    rules[{head!r}].remove({tuple(old.split())!r})")
                actions.append(f"    add({head!r}, {', '.join(map(repr, new))})")
        if actions:
            replace(files, path, end, "\n".join((*actions, end)))
    if "selection_frame_compiled" in choices:
        compiled_question(files, replace)
    if "placement_frame_compiled" in choices:
        compiled_placement(files, replace)
    frame_options = {
        "placement_frame",
        "placement_frame_productive",
        "selection_frame",
        "selection_frame_productive",
    }
    if choices & frame_options:
        files["frame_schema.py"] = FRAME_SOURCE.encode()
        if choices & {"placement_frame", "placement_frame_productive"}:
            placement(files, replace, "placement_frame_productive" in choices)
        if choices & {"selection_frame", "selection_frame_productive"}:
            questions(files, replace, "selection_frame_productive" in choices)
    return files
