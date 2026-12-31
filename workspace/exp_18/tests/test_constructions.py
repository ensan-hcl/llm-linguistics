import pytest

from workspace.exp_18.model import Grammar
from workspace.exp_18.model.constructions import Construction


@pytest.fixture(scope="module")
def grammar() -> Grammar:
    return Grammar()


def test_english_result_marker_licenses_a_novel_regular_action(grammar: Grammar) -> None:
    assert grammar.parse("The worker glorped the edge smooth.")
    assert not grammar.parse("The worker glorped the edge smoothness.")
    assert not Grammar(Construction.RESULTATIVE).parse("The worker glorped the edge smooth.")


def test_japanese_change_selects_state_form_and_theme_role(grammar: Grammar) -> None:
    assert grammar.parse("職人は床を滑らかに磨き直した。")
    assert not grammar.parse("職人は床を滑らかな磨き直した。")
    assert grammar.parse("木の床が滑らかになった。")
    assert not grammar.parse("木の床を滑らかになった。")
    assert grammar.parse("木の床は滑らかな手触りです。")


def test_result_of_placement_keeps_theme_and_location_distinct(grammar: Grammar) -> None:
    assert grammar.parse("Which box did the editor put the labels in?")
    assert grammar.parse("資料が机の上に置いてある。")
    assert not grammar.parse("資料に机の上に置いてある。")
    assert grammar.parse("窓が閉めてある。")
    assert not grammar.parse("窓が閉まってある。")


def test_cleft_focus_respects_the_role_in_its_source_clause(grammar: Grammar) -> None:
    assert grammar.parse("It was the alarm that the night guard reset.")
    assert not grammar.parse("It was the alarm that the night guard reset it.")
    assert grammar.parse("姉が弟を叩いたのは肩をだ。")
    assert not grammar.parse("姉が弟を叩いたのは石をだ。")
    assert grammar.parse("姉が友人に会ったのは学校でだ。")


def test_degree_result_projects_a_gradable_participial_state(grammar: Grammar) -> None:
    assert grammar.parse("The doctors were so tired that they left.")
    assert not Grammar(Construction.DEGREE_RESULT).parse(
        "The doctors were so tired that they left."
    )
