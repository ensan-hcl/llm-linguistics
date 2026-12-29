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


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("弟が何を読んだの？", True),
        ("母は何を食べるの？", True),
        ("先生は弟が書いた手紙を読んだ。", True),
        ("先生は弟が書く手紙を読んだ。", True),
        ("医者だ人が来た。", False),
        ("医者だった人が来た。", True),
        ("弟は本を読もう人に会った。", False),
    ],
)
def test_finite_relatives_and_sentence_final_no(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("学生が学校で3人勉強した。", True),
        ("学生が公園で１２人走った。", True),
        ("学生が三人歩いた。", True),
        ("荷物が駅に3人落ちた。", False),
        ("父は図書館で3冊の本を借りた。", True),
    ],
)
def test_decimal_and_floating_human_counts(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("父は窓口に写真を渡した。", True),
        ("母は駅に写真を送った。", True),
        ("先生は子どもに「部屋に入れ」と伝えた。", True),
        ("先生は子どもに「部屋に入れ」と鍵を渡した。", True),
        ("先生は子どもに「部屋に入れ」と飲んだ。", False),
    ],
)
def test_transfers_keep_quotation_distinct(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("弟は図書館で本を3冊借りた。", True),
        ("父はパンを3個買った。", True),
        ("学生が公園で3冊走った。", False),
        ("父は昨日2時間待った。", True),
        ("子どもが公園で3回走った。", True),
    ],
)
def test_bare_measure_and_object_count(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("学生が公園で十五人走った。", True),
        ("弟は本を二十三冊読んだ。", True),
        ("父は12万枚の紙を買った。", True),
        ("弟は本を十百冊読んだ。", False),
        ("弟は本を三羽読んだ。", False),
        ("父は鳥を三羽見た。", True),
        ("犬が庭で二匹歩いた。", True),
        ("学生は公園で十五人歩いた。", True),
        ("公園で十五人歩いた。", True),
        ("学生は公園で十五匹歩いた。", False),
        ("荷物が公園で3人落ちた。", False),
    ],
)
def test_compositional_kanji_numbers_and_animal_counters(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("何も父は書かなかった。", True),
        ("誰にも父の友人は電話しなかった。", True),
        ("何も読まなかった人は帰った。", True),
        ("何も読んだ人は帰らなかった。", False),
        ("何も父は書いた。", False),
    ],
)
def test_negative_polarity_can_precede_a_nonclausal_topic(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("食べそう。", True),
        ("子どもそう。", False),
        ("本を読みそうな人が来た。", True),
        ("本を読みそうだ人が来た。", False),
        ("犬が走りそうだった。", True),
        ("弟は本を読み損ねた。", True),
    ],
)
def test_stem_appearance_and_compounds(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("父は明日京都に行くそうだ。", True),
        ("弟は学校に行かなかったそうです。", True),
        ("彼は先生だそうです。", True),
        ("この子は話しそうです。", True),
        ("彼は先生そうです。", False),
    ],
)
def test_hearsay_selects_a_finite_clause(sentence: str, accepted: bool) -> None:
    assert Grammar().accepts(sentence) == accepted


@pytest.mark.parametrize(
    ("sentence", "accepted"),
    [
        ("子どもが庭で遊んでる。", True),
        ("弟は昨日公園を歩いてそうだ。", True),
        ("父が読んでた本を借りた。", True),
        ("犬はまだ走ってない。", True),
        ("この本は読んでやすい。", False),
    ],
)
def test_iru_contraction_does_not_create_a_general_empty_stem(
    sentence: str, accepted: bool
) -> None:
    assert Grammar().accepts(sentence) == accepted


def test_directional_goal_can_intervene_before_a_subject_count() -> None:
    grammar = Grammar()
    assert grammar.accepts("学生が先生へ三人走った。")
    assert grammar.accepts("犬が子どもへ二匹走った。")
    assert grammar.accepts("学生が新しい電車へ六人走った。")
    assert not grammar.accepts("学生が先生へ三冊走った。")
    assert not grammar.accepts("学生が新しい電車へ六冊走った。")
