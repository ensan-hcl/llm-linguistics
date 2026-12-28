import pytest

from workspace.exp_3.grammar import Grammar


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("家を出た。", True),
        ("何を食べたか教えてください。", True),
        ("医者だ人が来た。", False),
        ("医者だった人が来た。", True),
        ("本を読んで水を飲んだ。", True),
        ("一度も話した。", False),
        ("一度も話さなかった。", True),
        ("本を水を読んだ。", False),
    ],
)
def test_grammar(sentence: str, expected: bool) -> None:
    assert Grammar().accepts(sentence) == expected
