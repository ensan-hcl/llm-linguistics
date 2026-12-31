import pytest

from workspace.exp_20.__main__ import inspect
from workspace.exp_20.model import Grammar
from workspace.exp_20.model.xbar import Projection, Side


def symbols(tree: dict) -> set[str]:
    return {tree["symbol"]}.union(*(symbols(child) for child in tree["children"]))


def test_complement_direction_with_shared_projection() -> None:
    initial = Projection("X_BAR", "XP")
    final = Projection("X_BAR", "XP", Side.BEFORE)
    assert initial.complement("@X", "YP") == ("@X", "YP")
    assert final.complement("@X", "YP") == ("YP", "@X")
    assert initial.specifier("ZP") == final.specifier("ZP") == ("ZP", "X_BAR")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("The doctor saw an inexperienced editor.", {"SINGULAR", "NP_SG", "A_BAR_ATTR"}),
        ("本を学生が読んだ。", {"J_N_BAR", "J_KP_OBJ", "J_VP"}),
    ],
)
def test_bilingual_chart_uses_projections(text: str, expected: set[str]) -> None:
    result = inspect(text)
    assert result["structural"]
    assert expected <= symbols(result["derivation"])


def test_selected_object_slot_is_single_but_nominative_can_be_a_major_subject() -> None:
    grammar = Grammar()
    assert not grammar.parse("学生が本を手紙を読んだ。")
    assert grammar.parse("この家が窓が白い。")
