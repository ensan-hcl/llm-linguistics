import pytest

from workspace.exp_9.grammar import Grammar, Language


@pytest.mark.parametrize(
    ("language", "sentence"), [("en", "Caroline hid."), ("ja", "僕は学生だ。")]
)
def test_expansion_adds_parses_without_changing_syntax(language: Language, sentence: str) -> None:
    closed = Grammar(language, "closed")
    expanded = Grammar(language)

    assert expanded.rules == closed.rules
    assert not closed.segmentable(sentence)
    assert expanded.segmentable(sentence)
    assert expanded.accepts(sentence)
