import pytest

from workspace.exp_3.grammar import Grammar


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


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
        ("本を読むかどうか決めた。", True),
        ("何も食べるものがない。", True),
        ("何も食べた学生は眠らなかった。", False),
        ("東京へも大阪へも行った。", True),
        ("子どもが母を走っている。", False),
        ("父に何も食べないでほしい。", True),
        ("駅に着いた前に電話した。", False),
        ("先生は答えに教えた。", False),
        ("どの店が料理がおいしいですか。", True),
        ("学校で会議がある。", True),
        ("学校へ会議がある。", False),
        ("机の上で地図がある。", False),
        ("窓が閉めてある。", True),
        ("窓が閉まってある。", False),
        ("母は京都に荷物を送った。", True),
        ("弟は本を読まなくてはいけない。", True),
        ("本を読むしかない。", True),
        ("明日駅に行こうけど、その店には行かない。", False),
        ("本を三人借りた。", False),
        ("父は手紙を書き、母は電話した。", True),
        ("先生は昼食を食べ続いた。", False),
        ("資料を机の上に置いてある。", True),
        ("資料に机の上に置いてある。", False),
        ("父が寝ながら母は料理した。", False),
        ("学校の前を歩いた。", True),
        ("春になったと庭の花が咲く。", False),
        ("彼は学生ながら先生よりも日本語が上手だ。", True),
        ("部屋の窓に名前が書いてある。", True),
        ("部屋の窓で名前が書いてある。", False),
        ("私は弟に手紙を読んでしまわれた。", True),
        ("二冊の学生しか来なかった。", False),
        ("二人の学生しか来なかった。", True),
    ],
)
def test_grammar(grammar: Grammar, sentence: str, expected: bool) -> None:
    assert grammar.accepts(sentence) == expected


def test_semantic_case_ablation() -> None:
    assert not Grammar().accepts("子どもが母を走っている。")
    assert Grammar(semantic_cases=False).accepts("子どもが母を走っている。")
