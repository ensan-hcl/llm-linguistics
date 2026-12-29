import pytest

from workspace.exp_5.grammar import Grammar


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("何も父は書かなかった。", True),
        ("何も読んだ人は帰らなかった。", False),
        ("何も父は書いた。", False),
        ("母は兄にこの本を読んでほしい。", True),
        ("母は兄にこの本が読んでほしい。", False),
        ("学生が公園で十五人走った。", True),
        ("学生が公園で十五匹走った。", False),
        ("母は本を読み、兄は新しい本がほしい。", True),
    ],
)
def test_feature_composition(grammar: Grammar, sentence: str, accepted: bool) -> None:
    assert grammar.segmentable(sentence)
    assert grammar.accepts(sentence) == accepted


def test_missing_predicate_form_does_not_become_a_word(grammar: Grammar) -> None:
    sentence = "PRED_A_directive_pos"
    assert not grammar.segmentable(sentence)
    assert not grammar.accepts(sentence)
