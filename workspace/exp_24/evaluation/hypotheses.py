from .archive import MODEL

STAGES = (
    "xbar",
    "copy",
    "xbar_copy",
    "compact_xbar",
    "compact_copy",
    "compact_both",
    "extended_xbar",
    "extended_both",
)


def model_sources() -> dict[str, bytes]:
    return {
        path.relative_to(MODEL).as_posix(): path.read_bytes()
        for path in sorted(MODEL.rglob("*"))
        if path.is_file()
        and path.suffix in {".py", ".bin"}
        and path.name not in {"projection.py", "movement.py", "filter_repair.py", "fingerprints.py"}
    }


def edit(files: dict[str, bytes], file: str, old: str, new: str) -> None:
    source = files[file].decode()
    if source.count(old) != 1:
        raise ValueError(f"Expected one construction to replace in {file}: {old[:70]}")
    files[file] = source.replace(old, new).encode()


def add_xbar(files: dict[str, bytes]) -> None:
    files["projection.py"] = (
        (MODEL / "projection.py").read_text().split("\n\ndef nominal_projection")[0].encode()
    )
    en = "bilingual/english_rules.py"
    edit(
        files, en, "from .frames import", "from ..projection import Projection\nfrom .frames import"
    )
    edit(
        files,
        en,
        """        add(nominal_head, noun, f"ATTRIBUTIVE_PROPERTY {nominal_head}")""",
        """        phrase = "NP_PL" if lexical_head == "PL" else "NP_SG"
        projection = Projection(nominal_head, phrase)
        projection.head(add, noun)
        projection.adjunct(add, "ATTRIBUTIVE_PROPERTY")""",
    )
    edit(
        files,
        en,
        """            add(nominal_head, f"@MOST @ADJ {nominal_head}")
        add(
            nominal_head,
            f"@COMPOUND_MODIFIER {noun}",
            f"@ATTRIBUTIVE {nominal_head}",
            f"@V_ING {nominal_head}",
            f"@V_PART {nominal_head}",
        )""",
        """            projection.adjunct(add, "@MOST @ADJ")
        projection.adjunct(add, "@COMPOUND_MODIFIER", base=noun)
        projection.adjunct(add, "@ATTRIBUTIVE", "@V_ING", "@V_PART")""",
    )
    # Keep irregular and recursive XP alternatives separate from regular specifier projection.
    edit(
        files,
        en,
        """    add(
        "NP_SG",
        "@DET_SG SINGULAR",
        "@DET_ANY SINGULAR",
        "@NAME",""",
        """    Projection("SINGULAR", "NP_SG").specifiers(add, "@DET_SG", "@DET_ANY")
    add(
        "NP_SG",
        "@NAME",""",
    )
    edit(
        files,
        en,
        """    add(
        "NP_PL",
        "PLURAL",
        "@DET_PL PLURAL",
        "@CARD_PL PLURAL",
        "@DET_ANY PLURAL",
        "@DET_ANY @CARD_PL PLURAL",
        "@DEFINITENESS_PL PLURAL",
        "@ALL NP_PL",""",
        """    Projection("PLURAL", "NP_PL").specifiers(
        add, "", "@DET_PL", "@CARD_PL", "@DET_ANY", "@DET_ANY @CARD_PL", "@DEFINITENESS_PL"
    )
    add(
        "NP_PL",
        "@ALL NP_PL",""",
    )
    zh = "mandarin/grammar.py"
    edit(
        files,
        zh,
        "from .lexicon import",
        "from ..projection import Projection, merge\nfrom .lexicon import",
    )
    edit(
        files,
        zh,
        """    add("NP", "@NAME", "@WH", "NBAR", "QP", "@DEM QP")
    add("NBAR", "@N", "MODIFIER 的 @N")""",
        """    nominal = Projection("NBAR", "NP")
    add("NP", "@NAME", "@WH")
    nominal.specifiers(add, "")
    add("NP", "QP", "@DEM QP")
    nominal.head(add, "@N")
    nominal.adjunct(add, "MODIFIER 的", base="@N")""",
    )
    edit(
        files,
        zh,
        '    add("CORE", "VT NP", "VI", "@A", "@DEG @A", '
        '"是 NP", "有 NP", "VT", "BA", "BEI", "REPORT")',
        """    add("CORE", merge("VT", "NP"), "VI", "@A", merge("@A", "@DEG", final=True),
        "是 NP", "有 NP", "VT", "BA", "BEI", "REPORT")""",
    )
    ja = "bilingual/japanese.py"
    edit(files, ja, "from .frames import", "from ..projection import merge\nfrom .frames import")
    edit(
        files,
        ja,
        """JA_COUNTER_PHRASE = re.compile(
    rf"{JA_NUMBER}(?P<counter>[{JA_COUNTER}])の(?P<head>{JA_NOUN})(?=[がはをにへとでのも、。！？]|しか|だけ|ほど|ばかり|$)"
)""",
        """JA_COUNTER_PHRASE = re.compile(
    merge(
        rf"(?P<head>{JA_NOUN})", JA_NUMBER, rf"(?P<counter>[{JA_COUNTER}])", "の", final=True,
    ).replace(" ", "")
    + r"(?=[がはをにへとでのも、。！？]|しか|だけ|ほど|ばかり|$)"
)""",
    )


def add_copy(files: dict[str, bytes], explicit: bool) -> None:
    files["movement.py"] = (
        (MODEL / "movement.py").read_text().split("\n\ndef copy_schema")[0].encode()
    )
    en = "bilingual/english_rules.py"
    edit(
        files,
        en,
        "from .frames import",
        "from ..movement import english_copies\nfrom .frames import",
    )
    edit(
        files,
        en,
        """    return dict(rules)


REFLEXIVE_KINDS""",
        f"""    english_copies(rules, {explicit})
    return dict(rules)


REFLEXIVE_KINDS""",
    )
    zh = "mandarin/grammar.py"
    edit(
        files,
        zh,
        "from .lexicon import",
        "from ..movement import mandarin_copies\nfrom .lexicon import",
    )
    edit(
        files,
        zh,
        """    return (dict(rules), first_characters(rules, LEXICON))""",
        f"""    mandarin_copies(rules, {explicit})
    return (dict(rules), first_characters(rules, LEXICON))""",
    )


def add_compact_xbar(files: dict[str, bytes]) -> None:
    helper = (MODEL / "projection.py").read_text()
    files["projection.py"] = (
        helper[helper.index("def merge") : helper.index("class Projection")]
        + helper[helper.index("def nominal_projection") :]
    ).encode()
    en = "bilingual/english_rules.py"
    edit(
        files,
        en,
        "from .frames import",
        "from ..projection import nominal_projection\nfrom .frames import",
    )
    first = files[en].decode()
    start = first.index("    for nominal_head, lexical_head in")
    stop = first.index('        "@ALL NP_PL",', start)
    edit(
        files,
        en,
        first[start:stop],
        """    for bar, head, phrase, specifiers in (
        ("SINGULAR", "SG", "NP_SG", "@DET_SG|@DET_ANY"),
        ("PLURAL", "PL", "NP_PL", "|@DET_PL|@CARD_PL|@DET_ANY|@DET_ANY @CARD_PL|@DEFINITENESS_PL"),
        ("MASS", "MASS", "NP_SG", "|@DET_ANY|@DEFINITENESS_PL|LOTS"),
    ):
        noun = f"@N_{head}"
        adjuncts = ["ATTRIBUTIVE_PROPERTY", "@ATTRIBUTIVE", "@V_ING", "@V_PART"]
        if head != "MASS":
            adjuncts.append("@MOST @ADJ")
        nominal_projection(add, noun, bar, phrase, specifiers, adjuncts)
        add(bar, f"@COMPOUND_MODIFIER {noun}")
    add("NP_SG", "@NAME", "@INDEFINITE", "NP_SG PP")
    add(
        "NP_PL",
""",
    )
    zh = "mandarin/grammar.py"
    edit(
        files,
        zh,
        "from .lexicon import",
        "from ..projection import nominal_projection\nfrom .lexicon import",
    )
    edit(
        files,
        zh,
        """    add("NP", "@NAME", "@WH", "NBAR", "QP", "@DEM QP")
    add("NBAR", "@N", "MODIFIER 的 @N")""",
        """    add("NP", "@NAME", "@WH", "QP", "@DEM QP")
    nominal_projection(add, "@N", "NBAR", "NP", "", ("MODIFIER 的",), recursive=False)""",
    )


def add_compact_copy(files: dict[str, bytes]) -> None:
    helper = (MODEL / "movement.py").read_text()
    files["movement.py"] = helper[helper.index("def copy_schema") :].encode()
    en = "bilingual/english_rules.py"
    edit(
        files, en, "from .frames import", "from ..movement import copy_schema\nfrom .frames import"
    )
    edit(
        files,
        en,
        """        "@WH_GAP INV_GAP",
        "@WHDET SINGULAR INV_GAP",
        "@WHDET PLURAL INV_GAP",""",
        """        *copy_schema(("@WH_GAP", "@WHDET SINGULAR", "@WHDET PLURAL"), ("INV_GAP",)),""",
    )
    source = files[en].decode()
    start = source.index('    add("EMBED", "@WH_GAP GAP_CLAUSE"')
    stop = source.index('    add(\n        "GAP_TAIL",', start)
    edit(
        files,
        en,
        source[start:stop],
        """    add(
        "EMBED", "@WH_ADJUNCT SIMPLE", "@WH_ADJUNCT INFINITIVE", "@INFINITIVAL_POLAR_C INFINITIVE"
    )
    add("EMBED", *copy_schema(
        ("@WH_GAP", "@WHDET SINGULAR", "@WHDET PLURAL"), ("GAP_CLAUSE", "@TO GAP_BARE")
    ))
    for noun, agreement in (("SINGULAR", "third"), ("PLURAL", "plural")):
        add("EMBED", f"@WHDET {noun} PRED_{agreement}")
""",
    )
    zh = "mandarin/grammar.py"
    edit(
        files,
        zh,
        "from .lexicon import",
        "from ..movement import copy_schema\nfrom .lexicon import",
    )
    edit(
        files,
        zh,
        '    add("ROOT", "NP @WHADV PRED")',
        '    add("ROOT", *copy_schema(("@WHADV",), ("PRED",), subject="NP", in_situ=True))',
    )


def add_predicate_projections(files: dict[str, bytes]) -> None:
    en = "bilingual/english_rules.py"
    zh = "mandarin/grammar.py"
    edit(
        files,
        en,
        "from ..projection import nominal_projection",
        "from ..projection import merge, nominal_projection",
    )
    edit(
        files,
        zh,
        "from ..projection import nominal_projection",
        "from ..projection import merge, nominal_projection",
    )
    source = files[en].decode()
    start = source.index('        add(\n            f"TAG_PRED_{agreement}"')
    stop = source.index('        if verb == "BE":', start)
    edit(
        files,
        en,
        source[start:stop],
        """        for label, head, complement in (
            ("TAG_PRED", f"@ECHO_{lexical_auxiliary}", phrase),
            ("PRED", auxiliary, phrase),
            ("GAP_PRED", auxiliary, gapped),
        ):
            add(f"{label}_{agreement}", merge(head, complement), merge(head, "@NEG", complement))
        inversion = f"INV_{gapped}"
        for label, complement in (("QUESTION", phrase), (inversion, gapped)):
            add(
                label,
                merge(auxiliary, subject, complement),
                merge(auxiliary, "@CONTRACTED_NEG", subject, complement),
            )
""",
    )
    edit(
        files,
        en,
        'f"@{lexical_kind}_{form} {complement}"',
        'merge(f"@{lexical_kind}_{form}", complement)',
    )
    edit(
        files,
        zh,
        '    add("CORE", "VT NP", "VI", "@A", "@DEG @A", '
        '"是 NP", "有 NP", "VT", "BA", "BEI", "REPORT")',
        """    add("CORE", *(merge(head, "NP") for head in ("VT", "是", "有")),
        "VI", "@A", merge("@A", "@DEG", final=True), "VT", "BA", "BEI", "REPORT")""",
    )
    edit(
        files,
        zh,
        '    add("VT", "@VT", "@VT @RES", "@VT ASP", "@VT @RES ASP")\n'
        '    add("VI", "@VI", "@VI ASP")',
        """    for projection, head, results in (("VT", "@VT", ("", "@RES")), ("VI", "@VI", ("",))):
        add(projection, *(merge(head, res, asp) for res in results for asp in ("", "ASP")))""",
    )


def structural_sources(stage: str) -> dict[str, bytes]:
    files = model_sources()
    if stage in {"xbar", "xbar_copy"}:
        add_xbar(files)
    if stage in {"copy", "xbar_copy"}:
        add_copy(files, explicit=True)
    if stage in {"compact_xbar", "compact_both", "extended_xbar", "extended_both"}:
        add_compact_xbar(files)
    if stage in {"compact_copy", "compact_both", "extended_both"}:
        add_compact_copy(files)
    if stage in {"extended_xbar", "extended_both"}:
        add_predicate_projections(files)
    return files
