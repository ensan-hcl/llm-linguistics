from collections import defaultdict
from collections.abc import Iterator

from llm_linguistics.chart import Derivation, derive
from llm_linguistics.mdl import predict
from workspace.exp_24.evaluation.archive import package
from workspace.exp_24.evaluation.compare import ENTRY
from workspace.exp_24.evaluation.hypotheses import structural_sources
from workspace.exp_24.evaluation.source_bundle import bundled_sources
from workspace.exp_24.model.bilingual.english_rules import build_rules
from workspace.exp_24.model.mandarin.grammar import LEXICON, chart
from workspace.exp_24.model.movement import english_copies, mandarin_copies
from workspace.exp_24.model.projection import Projection, merge
from workspace.exp_24.model.separate import english


def copies(tree: Derivation) -> Iterator[tuple[str, bool]]:
    if tree.symbol.startswith("COPY_"):
        yield tree.symbol, tree.start != tree.end
    for child in tree.children:
        yield from copies(child)


def test_projection_keeps_head_order_and_inserts_specifiers_at_phrase_level() -> None:
    rules: dict[str, list[str]] = defaultdict(list)

    def add(category: str, *alternatives: str) -> None:
        rules[category].extend(alternatives)

    nominal = Projection("N_BAR", "NP")
    nominal.head(add, "N")
    nominal.adjunct(add, "REL", before=False)
    nominal.specifiers(add, "", "DET")
    assert rules == {"N_BAR": ["N", "N_BAR REL"], "NP": ["N_BAR", "DET N_BAR"]}
    assert merge("N", "NUM", "CL", final=True) == "NUM CL N"


def test_fronted_copy_sites_and_in_situ_copy_sites_in_derivations() -> None:
    inputs = english().chart_input("Who did the doctor visit?")
    assert inputs is not None
    surface, _, lexicon = inputs
    en = build_rules()
    english_copies(en, explicit=True)
    fronted = derive(surface, en, lexicon)
    assert fronted is not None
    assert list(copies(fronted)) == [("COPY_OBJECT_HIGH_@WH_GAP", True), ("COPY_OBJECT_LOW", False)]

    zh = {head: alternatives[:] for head, alternatives in chart()[0].items()}
    mandarin_copies(zh, explicit=True)
    in_situ = derive("老师为什么看报告", zh, LEXICON)
    assert in_situ is not None
    assert list(copies(in_situ)) == [
        ("COPY_IN_SITU_HIGH", False),
        ("COPY_IN_SITU_LOW_@WHADV", True),
    ]


def test_compiled_and_bundled_theory_preserves_rules_for_single_queries() -> None:
    examples = [
        ("en", "Who did the doctor visit?"),
        ("en", "Who did the doctor visit the nurse?"),
        ("ja", "三人の学生が来た。"),
        ("zh", "老师为什么看报告？"),
    ]
    base = package(structural_sources("baseline"), *ENTRY)
    merged = package(bundled_sources(structural_sources("xbar_copy"), "bz2_stream"), *ENTRY)
    assert predict(merged, examples) == predict(base, examples) == [True, False, True, True]
