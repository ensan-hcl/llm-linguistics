import pytest

from workspace.exp_21.__main__ import inspect
from workspace.exp_21.model import Grammar
from workspace.exp_21.model.movement import EN_OPERATOR, JA_OPERATOR


@pytest.mark.parametrize(
    ("text", "chain", "role", "lower_pronounced"),
    [
        ("Who did the editor see?", "EN_OPERATOR", "OBJECT", False),
        ("Who left?", "EN_OPERATOR", "SUBJECT", False),
        ("The memo that the teacher read disappeared.", "EN_OPERATOR", "OBJECT", False),
        ("The shelf was talked about.", "EN_THEME", "OBLIQUE_THEME", False),
        ("A ladder is climbed up by the cashiers.", "EN_THEME", "THEME", False),
        ("Which box did the editor put the labels in?", "EN_OPERATOR", "OBLIQUE", False),
        ("学生が何を読んだか。", "JA_OPERATOR", "OBJ", True),
        ("どこで弟は兄の名前を書いたか。", "JA_OPERATOR", "ADJUNCT", True),
        ("学生が読んだ本を使った。", "JA_RELATIVE", "OBJECT", False),
        ("本が学生に読まれた。", "JA_THEME", "THEME", False),
    ],
)
def test_bilingual_copy_derivations(
    text: str, chain: str, role: str, lower_pronounced: bool
) -> None:
    result = inspect(text)
    assert result["structural"]
    (link,) = [link for link in result["chains"] if link["chain"] == chain]
    upper, lower = link["copies"]
    assert upper["pronounced"] is not lower_pronounced
    assert lower["pronounced"] is lower_pronounced
    assert lower["slot"] == role
    assert all(
        (copy["offsets"][0] < copy["offsets"][1]) == copy["pronounced"] for copy in (upper, lower)
    )


def test_spellout_uses_one_copy_and_the_grammar_checks_it() -> None:
    grammar = Grammar()
    english = EN_OPERATOR.spell_out("{upper} did the editor read {lower}?", "Which book")
    japanese = JA_OPERATOR.spell_out("{upper}学生が{lower}読んだか。", "何を")
    assert english == "Which book did the editor read?"
    assert japanese == "学生が何を読んだか。"
    assert grammar.parse(english)
    assert grammar.parse(japanese)
    assert not grammar.parse("Which book did the editor read the book?")
