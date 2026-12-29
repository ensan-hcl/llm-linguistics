import pytest

from workspace.exp_4.grammar import Grammar


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("母は兄にこの本を読んでほしい。", True),
        ("母は兄にこの本が読んでほしい。", False),
        ("母は本を読んで、兄は新しい本がほしい。", True),
        ("父が帰ったあとに、弟は買い物に行った。", True),
        ("壁に名前が鉛筆で書いてある。", True),
    ],
)
def test_wishes_and_temporal_nominals(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted
