import pytest

from workspace.exp_17.model import Grammar


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


def test_reflexive_uses_its_clause_subject(grammar: Grammar) -> None:
    assert grammar.parse("He knows that she respects herself.")
    assert not grammar.parse("He knows that she respects himself.")


def test_raising_preserves_existential_associate_number(grammar: Grammar) -> None:
    assert grammar.parse("There seem to be several reports on the table.")
    assert not grammar.parse("There seems to be several reports on the table.")


def test_extraction_requires_a_slot_in_the_embedded_clause(grammar: Grammar) -> None:
    assert grammar.parse("Which memo did the reviewer say the intern checked?")
    assert not grammar.parse("Which memo did the reviewer say the intern slept?")
    assert grammar.parse("Who did the dentist say that the intern arrived with?")


def test_floating_classifier_respects_clause_boundaries(grammar: Grammar) -> None:
    assert grammar.parse("本を学生が三冊買った。")
    assert grammar.parse("学生が本を三人買った。")
    assert not grammar.parse("学生が帰ったので本を三人買った。")


def test_matrix_negation_can_license_a_matrix_argument(grammar: Grammar) -> None:
    assert grammar.parse("誰も花子が来ることを知らなかった。")
    assert not grammar.parse("私は誰も味方になってくれたことを忘れなかった。")
