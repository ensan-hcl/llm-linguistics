from collections import defaultdict
from functools import cache

from llm_linguistics.chart import Rule

from ..mandarin.lexicon import CLASSIFIER
from .profiles import PROFILES


@cache
def compile_rules(language: str) -> dict[str, list[Rule]]:
    profile = PROFILES[language]
    rules: dict[str, list[Rule]] = defaultdict(list)

    def add(head: str, *alternatives: str) -> None:
        rules[head].extend(tuple(alt.split()) for alt in alternatives)

    def projection(head: str, *dependents: str) -> str:
        ordered = (*dependents, head) if profile.head_final else (head, *dependents)
        return " ".join(ordered)

    # A phrase has a lexical head and ordered specifiers, complements and modifiers.
    add("ATTR", "@ADJ", "@DEG ATTR")
    add("NMOD", "ATTR", "GENITIVE")
    add("NOMINAL_MOD", "NMOD", "RELATIVE")
    add("RELATIVE", "REL @RELINK" if profile.overt_relative_link else "REL")
    add("REL", "GAP_PRED", "NP GAP_PRED", "FRAME")
    add("GAP_PRED", "VERB", "AUX GAP_PRED", "MODIFIER GAP_PRED")
    add("GENITIVE", "NP @GEN", "@POSS")
    add("ROOT", "CLAUSE", "CLAUSE @FINAL")
    add("CLAUSE", "FRAME", "MODIFIER CLAUSE", "CLAUSE @COORD FRAME", "CLAUSE @COMMA FRAME")
    add("MODIFIER", "@ADV", "@TIME", "PP")
    add("COMPLEMENT", "CLAUSE", "@COMP CLAUSE")
    add("PP", projection("@ADP", "NP"))
    add("WHNP", "@WH", "@WHDET NBAR")
    add("NP", "WHNP", "@PROPER", "@PRON", "NP @NCOORD NP")
    if not profile.agreement:
        add("NP", "NBAR", "@DET NBAR")

    nominals = ("NBAR", "NOM_SG", "NOM_PL", "NOM_MASS") if profile.agreement else ("NBAR",)
    for noun in nominals:
        add(noun, f"@{noun}", f"NMOD {noun}")
        if profile.prenominal_relative:
            add(noun, f"RELATIVE {noun}")
        else:
            add(noun, f"{noun} @RELINK REL", f"{noun} PP")
    if profile.agreement:
        add("NBAR", "NOM_SG", "NOM_PL", "NOM_MASS")
        add("NP3", "@DET_SG NOM_SG", "@DET NOM_SG", "@PROPER", "@PRON3", "NOM_MASS")
        add("NPP", "@DET NOM_PL", "@DET_PL NOM_PL", "NOM_PL", "@PRONP", "NP @NCOORD NP")
        add("NP", "NP3", "NPP", "@DET NOM_MASS", "@PRON_OBJ", "@FIRST")
        add("NMOD", "@PART_MOD")
        add("NP3", "@POSS NOM_SG", "NP3 @RELINK REL")
        add(
            "NPP",
            "@QUANT NOM_PL",
            "@QUANT @THAN @COUNT NOM_PL",
            "@BOUND @QUANT @COUNT NOM_PL",
            "@POSS NOM_PL",
        )
        add("NP3", "@DET @LOT PP")
    if profile.classifier:
        link = " @COUNTLINK" if profile.case_marking else ""
        add("NP", "QUANTITY", "@DET QUANTITY", "@DET @CL")
        if language == "zh":
            for classifier in CLASSIFIER:
                add("QUANTITY", f"@NUM {classifier} @COUNT_{classifier}")
                add("QUANTITY", f"{classifier} @COUNT_{classifier}")
        else:
            add("QUANTITY", f"@NUM @CL{link} NBAR", "@NUM @CL")
    if profile.case_marking:
        add("SUBJ", "NP @NOM", "NP @TOPIC")
        add("OBJ", "NP @ACC")
        add("OBLIQUE", "NP @DAT", "NP @OBL")
        add("FRAME", "SUBJ PRED", "OBJ SUBJ PRED", "OBLIQUE SUBJ PRED")
        add("FRAME", "SUBJ OBLIQUE PRED", "PRED")
        add("COMPLEMENT", "CLAUSE @COMP")
    elif not profile.agreement:
        add("SUBJ", "NP")
        add("OBJ", "NP")
        add("FRAME", "SUBJ PRED", "PRED", "TOPIC @COMMA FRAME")
        add("TOPIC", "NBAR", "NP")
    else:
        add("SUBJ", "NP3", "NPP", "@FIRST")
        add("OBJ", "NP")
        add("FRAME", "NP3 PRED3", "NPP PREDP", "@FIRST PREDF")
        add("FRAME", "SUBJ @PAST_AUX VP", "SUBJ @MOD VP", "SUBJ @MOD @NEG VP")
        add(
            "FRAME",
            "SUBJ @PAST_AUX @NEG VP",
            "SUBJ @PAST_BE BE_COMP",
            "SUBJ @HAVE_PST PARTICIPLE",
            "@FOCUS FRAME",
        )
        add("FRAME", "SUBJ @PAST_BE @NEG BE_COMP")
        for group in ("3", "P", "F"):
            add(
                f"PRED{group}",
                f"CORE{group}",
                f"@BE{group} BE_COMP",
                f"@DO{group} @NEG VP",
                f"@BE{group} @NEG BE_COMP",
                f"@HAVE{group} PARTICIPLE",
                f"@HAVE{group} @NEG PARTICIPLE",
                f"MODIFIER PRED{group}",
            )

    add("AUX", "@NEG", "@MOD", "@ASPAUX")
    add("PRED", "CORE", "MODIFIER PRED", "AUX PRED", "PASSIVE")
    add("BE_COMP", "ATTR", "OBJ", "PP", "PROGRESSIVE", "PASSIVE")
    forms = {"CORE": ("", "VERB")}
    if profile.agreement:
        forms = {
            "CORE3": ("_3", "VERB3"),
            "COREP": ("_0", "VERB0"),
            "COREF": ("_0", "VERB0"),
            "VP": ("_0", "VERB0"),
            "PROGRESSIVE": ("_ING", "VERB_ING"),
            "PARTICIPLE": ("_PART", "VERB_PART"),
        }
    for head, (form, verb) in forms.items():
        endings = (form, "_PST") if head.startswith("CORE") and profile.agreement else (form,)
        for suffix in endings:
            inflected = f"@V{suffix}"
            add(verb, inflected, *(("@V @ASPECT",) if profile.postverbal_aspect else ()))
            add(head, f"@VI{suffix}", projection(f"@VT{suffix}", "OBJ"))
            add(
                head,
                projection(f"@VD{suffix}", "OBJ", "OBJ"),
                projection(f"@VC{suffix}", "COMPLEMENT"),
            )
            if profile.postverbal_aspect:
                add(
                    head,
                    "@VI @ASPECT",
                    "@VT @ASPECT OBJ",
                    "@VT @RESULT OBJ",
                    "@VT @RESULT @ASPECT OBJ",
                )
        add(head, f"{head} PP", f"{head} @ADV")
        if profile.case_marking:
            add(head, f"OBLIQUE {head}")
    if profile.agreement:
        add("VERB", "VERB3", "VERB0", "VERB_PART")
        add("VP", "@BE0 BE_COMP", "@HAVE0 PARTICIPLE", "@NEG VP", "MODIFIER VP")
        add("PARTICIPLE", "@BE_PART BE_COMP", "@ADV PARTICIPLE")
        add("PROGRESSIVE", "@BE_ING BE_COMP", "@ADV PROGRESSIVE")
        add("INFINITIVE", "@INF VP")
        add(
            "FRAME",
            "@EXPLETIVE @PAST_BE OBJ PP",
            "@EXPLETIVE @BE3 OBJ PP",
            "@EXPLETIVE @BEP OBJ PP",
            "@EXPLETIVE @PAST_BE @NEG OBJ PP",
            "@EXPLETIVE @BE3 @NEG OBJ PP",
            "@EXPLETIVE @BEP @NEG OBJ PP",
        )
        add("PASSIVE", "@REPORT_PART COMPLEMENT")
        add("GAP_PRED", "@CONTROL_0 OBJ @INF GAP_PRED", "VP_GAPPED")
        add("VP_GAPPED", "@INF VERB0", "MODIFIER VP_GAPPED")
        add("PASSIVE", "@V_PART", "@V_PART @AGENT OBJ")
        add("REL", "SUBJ GAP_PRED", "FRAME")
        add("GAP_PRED", "SUBJ @PAST_AUX VERB0", "VERB @ADP")
        add("ROOT", "INVERTED", "WHNP INVERTED", "WHNP PRED3", "@WHADV INVERTED")
        add(
            "INVERTED",
            "@QUESTION_AUX SUBJ VP",
            "@QUESTION_AUX SUBJ @NEG VP",
            "@QUESTION_AUX @NEG SUBJ VP",
            "@QUESTION_AUX SUBJ BE_COMP",
            "@QUESTION_AUX SUBJ GAP_PRED",
            "@QUESTION_AUX SUBJ",
        )
    elif profile.case_marking:
        add("PASSIVE", "@PASSIVE", "OBJ @PASSIVE", "OBLIQUE @PASSIVE")
        add("CORE", "ATTR @COPULA", "OBJ @RESULT VERB", "COMPLEMENT @REPORT", "NP @COPULA")
        add("FRAME", "TOPIC @COMMA FRAME")
        add("TOPIC", "SUBJ", "OBLIQUE")
        add("NP", "NBAR @DET NBAR")
        add("REL", "SUBJ GAP_PRED", "OBJ GAP_PRED", "OBLIQUE GAP_PRED")
    else:
        add(
            "PASSIVE",
            "@PASSMARK @VT @RESULT",
            "@PASSMARK NP @VT @RESULT",
            "@PASSMARK @VT @ASPECT",
            "@PASSMARK NP @VT @ASPECT",
        )
        add(
            "CORE",
            "ATTR",
            "@COPULA NP",
            "@REPORT COMPLEMENT",
            "NP @COORD CORE",
            "@VT @RESULT",
            "@DISPOSAL NP @VT @RESULT",
            "@DISPOSAL NP @VT PP",
            "@DISPOSAL NP @VT @RESULT @ASPECT",
            "@GO @PLACE CORE",
            "@VT PP",
            "@VT OBJ PP",
            "@VT @DEGREE @DEG ATTR",
        )
        add("REL", "NP PRED", "PRED OBJ")
        add("PRED", "@ATTITUDE PRED")
        add(
            "CORE",
            "@VT @DEGREE ATTR",
            "@VI @DEGREE ATTR",
            "@ACTIVITY @ASPECT @NUM @MEASURE @HOUR",
            "@VT OBJ @COMMA @VT @DEGREE ATTR",
            "@REPORT NP PRED",
            "@NEG NP @GEN NBAR",
        )
        add("PP", "@ADP @PLACE @LOC_SUFFIX")
        add("GAP_PRED", "@VT @ASPECT", "@VT @RESULT @ASPECT")
        add("MODIFIER", "@WHADV", "@PREP_VERB NP")
        add("GENITIVE", "PP @GEN")
        add("NP", "@PLACE @LOC_SUFFIX NP", "@PLACE @LOC_SUFFIX @GEN NP")
    return dict(rules)
