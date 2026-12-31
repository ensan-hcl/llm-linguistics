import pytest

from llm_linguistics.mdl import predict
from workspace.exp_23.evaluation.archive import fit_repairs, package
from workspace.exp_23.evaluation.compare import grammar_files
from workspace.exp_23.model.unified.grammar import Unified


@pytest.mark.parametrize(
    ("language", "good", "bad"),
    [
        ("en", "The student reads the book.", "The students reads the book."),
        ("ja", "学生が本を読んだ。", "学生が本読がんだ。"),
        ("zh", "老师把报告看完了。", "老师了读那本书。"),
        ("zh", "老师为什么看这本书？", "老师为什么看这本书吗？"),
    ],
)
def test_shared_grammar_uses_language_specific_order_and_marking(
    language: str, good: str, bad: str
) -> None:
    structure = Unified(language)
    assert structure.base(good)
    assert not structure.base(bad)


def test_compiled_rule_tables_and_common_repair_codec() -> None:
    examples = [
        ("en", "Who did the student see?"),
        ("ja", "学生が何を読んだか。"),
        ("zh", "老师读了什么？"),
    ]
    shared = grammar_files("unified")
    expanded = grammar_files("expanded")
    assert predict(package(*shared), examples) == [True, True, True]
    assert predict(package(*expanded), examples) == [True, True, True]
    assert predict(fit_repairs(*shared, {examples[2]}), examples) == [True, True, False]


def test_coverage_extension_runs_in_an_isolated_archive() -> None:
    archive = package(*grammar_files("coverage"))
    examples = [("ja", "父の家には古い机があった。"), ("zh", "老师把报告看完了。")]
    assert predict(archive, examples) == [True, True]


def test_incremental_integration_preserves_existing_analyses() -> None:
    examples = [
        ("ja", "このビルはとても高い。"),
        ("ja", "太郎は胸が痛む。"),
        ("ja", "泳ぐことが好きだ。"),
        ("ja", "野菜を切り、母は新聞を読んだ。"),
        ("ja", "庭に花が二つ咲いた。"),
        ("en", "The editor read any report."),
        ("en", "The editor didn't read any report."),
        ("zh", "他看不看那本书吗？"),
        ("zh", "她问老师看不看那本书吗？"),
    ]
    separate = predict(package(*grammar_files("separate")), examples)
    assert separate == [True, True, True, True, True, False, True, False, True]
    assert predict(package(*grammar_files("preserved")), examples) == separate
