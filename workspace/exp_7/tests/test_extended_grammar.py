import pytest

from workspace.exp_7.grammar import Grammar


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("An honest librarian found the report.", True),
        ("A honest librarian found the report.", False),
        ("The lawyer's books were near the printer.", True),
        ("The lawyer's books was near the printer.", False),
        ("Never have the assistants read any manuscripts.", True),
        ("Never the assistants have read any manuscripts.", False),
        ("There aren't any bottles near the shelf.", True),
        ("The doctors reviewed and repaired the printer.", True),
        ("The doctors reviewed and repairs the printer.", False),
    ],
)
def test_features_after_cumulative_selection(
    grammar: Grammar, sentence: str, accepted: bool
) -> None:
    assert grammar.accepts(sentence) == accepted


def test_layered_control_preserves_one_gap(grammar: Grammar) -> None:
    assert grammar.accepts("Which book did the editor expect her to try to read?")
    assert not grammar.accepts("Which book did the editor expect her to try to read it?")
