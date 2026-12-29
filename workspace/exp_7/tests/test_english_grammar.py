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


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("A tired intern found an old report.", True),
        ("An tired intern found a old report.", False),
        ("The librarian was read a letter.", True),
        ("The editor read her a letter.", True),
        ("The editor will not have been ready to read any manuscripts.", True),
        ("Didn’t the editor have reviewed the letters?", False),
        ("Which report had the teacher been ready to read?", True),
        ("Which report had the teacher been ready to read it?", False),
    ],
)
def test_continuation_composition(grammar: Grammar, sentence: str, accepted: bool) -> None:
    assert grammar.accepts(sentence) == accepted


def test_candidate_lexicons_are_isolated() -> None:
    assert Grammar(["few"]).segmentable("Many editors left.")
    assert not Grammar([]).segmentable("Many editors left.")


@pytest.mark.parametrize(
    ("extension", "sentence"),
    [
        ("path_dependents", "The students walked the path."),
        ("stative_perception", "The printer sounds loud."),
    ],
)
def test_lexical_candidates_without_article_extension(extension: str, sentence: str) -> None:
    assert Grammar([extension]).accepts(sentence)
