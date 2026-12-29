import pytest

from workspace.exp_7.grammar import Grammar


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("Those editors near the cabinet have left.", True),
        ("Those editor near the cabinet has left.", False),
        ("Does the editor read the letters?", True),
        ("Does the editor reads the letters?", False),
        ("The editor did not say that the assistant read any reports.", True),
        ("The editor who did not smile read any reports.", False),
        ("Any assistant can read any report.", True),
        ("The student worked without any books.", True),
        ("Who did the teacher say reviewed the letter?", True),
        ("Who did the teacher say that reviewed the letter?", False),
        ("Who did the teacher say that the doctor called?", True),
        ("Who did the teacher say that the doctor called her?", False),
        ("The editor knows if the assistants have read any articles.", True),
        ("Which article does the editor know if the assistants read?", False),
        ("The report the intern reviewed was ready.", True),
    ],
)
def test_composed_clause_constraints(grammar: Grammar, sentence: str, accepted: bool) -> None:
    assert grammar.segmentable(sentence)
    assert grammar.accepts(sentence) == accepted
