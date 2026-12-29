import pytest

from workspace.exp_6.features import ArgumentFeatures, Dependent, Function, frames
from workspace.exp_6.grammar import Grammar


@pytest.fixture(scope="module")
def feature_grammar() -> Grammar:
    return Grammar()


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("父が本を読んだ。", True),
        ("本を父が読んだ。", True),
        ("父が何も読まなかった。", True),
        ("何も父が読まなかった。", False),
        ("何も父は読まなかった。", True),
        ("何も父は読んだ。", False),
        ("学生が公園で十五人走った。", True),
        ("学生が公園で十五匹走った。", False),
        ("父は兄に本を読んでほしい。", True),
        ("父は本を読み、兄は新しい本がほしい。", True),
    ],
)
def test_clause_realization(feature_grammar: Grammar, sentence: str, accepted: bool) -> None:
    assert feature_grammar.segmentable(sentence)
    assert feature_grammar.accepts(sentence) == accepted


def test_head_selection_and_linear_order_are_independent() -> None:
    frame = dict(frames())["T"]
    head = frame.head(negative=True)
    nominative = Dependent("NOM", Function.NOMINATIVE)
    object_role = Dependent("ACC", Function.ACCUSATIVE)
    indexed_npi = Dependent("NPI_INDEX", Function.INDEXED_NPI)
    initial = ArgumentFeatures()
    after_npi = initial.attach(indexed_npi)

    assert not head.valence.permits(initial, Dependent("NOM_MOBILE", Function.NOMINATIVE))
    assert head.valence.permits(after_npi, nominative)
    assert not head.order.permits(after_npi, nominative)
    assert head.order.permits(after_npi, Dependent("TOPIC_LEXICAL", Function.LEXICAL_TOPIC))
    assert head.valence.permits(after_npi, object_role)
    assert not head.valence.permits(after_npi.attach(object_role), object_role)


def test_event_frame_requires_an_overt_nominative() -> None:
    head = dict(frames())["E_EVENT"].head(negative=False)
    initial = ArgumentFeatures()
    assert not head.valence.saturated(initial)
    assert head.valence.saturated(initial.attach(Dependent("NOM_EVENT", Function.NOMINATIVE)))
