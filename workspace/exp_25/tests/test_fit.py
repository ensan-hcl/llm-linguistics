from llm_linguistics.mdl import predict
from workspace.exp_25.evaluation.archive import package
from workspace.exp_25.evaluation.fit import ENTRY, assert_reference_sources, encode
from workspace.exp_25.evaluation.hypotheses import compile_model


def test_control_repackages_identically() -> None:
    assert_reference_sources()


def test_shared_nominal_slots_keep_language_order() -> None:
    examples = [
        ("en", "The doctor read those books."),
        ("ja", "太郎は二冊の本を読んだ。"),
        ("zh", "小王看了那本书。"),
        ("zh", "小王看了两封书。"),
    ]
    base = package(encode(compile_model(()), "exact"), *ENTRY)
    candidate = package(encode(compile_model(("nominal_schema",)), "exact"), *ENTRY)
    assert predict(base, examples) == predict(candidate, examples)


def test_shared_scope_pipeline_preserves_licensing_across_languages() -> None:
    examples = [
        ("en", "She read any books."),
        ("en", "She did not read any books."),
        ("ja", "誰も来た。"),
        ("ja", "誰も来なかった。"),
        ("zh", "小王看了什么吗？"),
        ("zh", "小王看了什么？"),
    ]
    base = package(encode(compile_model(()), "exact"), *ENTRY)
    scoped = package(encode(compile_model(("scope_pipeline",)), "exact"), *ENTRY)
    assert predict(scoped, examples) == predict(base, examples)


def test_compact_chart_reuses_the_human_classifier_membership() -> None:
    profiles = ("possessor_location", "privative_modifier", "recipient_selection")
    examples = [
        ("zh", "小陈给那份菜单小林。"),
        ("zh", "小陈给小林那份菜单。"),
        ("zh", "这张地图，已经在同学厨房看过了。"),
        ("zh", "护士是没学生的老师。"),
    ]
    direct = package(encode(compile_model(profiles), "exact"), *ENTRY)
    compact = package(encode(compile_model((*profiles, "compact_chart_actions")), "exact"), *ENTRY)
    assert predict(direct, examples) == predict(compact, examples) == [False, True, True, True]


def test_question_and_placement_frames_have_compiled_realizations() -> None:
    prior = ("compact_chart_actions", "possessor_location", "recipient_selection")
    questions = [
        ("en", "John wondered who left."),
        ("ja", "太郎は花子が何を読んだか尋ねた。"),
        ("ja", "太郎は花子が何をか読んだ尋ねた。"),
        ("zh", "小王问小李在哪儿看到照片的。"),
    ]
    placement = [
        ("en", "Which book did John give Mary?"),
        ("ja", "太郎は机の上に本を置いた。"),
        ("zh", "小陈把信放在教室里。"),
        ("zh", "小陈把信放在桌上了。"),
    ]
    for name, examples, expected in (
        ("selection_frame", questions, [True, True, False, True]),
        ("placement_frame", placement, [True, True, True, False]),
    ):
        direct = package(encode(compile_model((*prior, f"{name}_productive")), "exact"), *ENTRY)
        expanded = package(encode(compile_model((*prior, f"{name}_compiled")), "exact"), *ENTRY)
        assert predict(direct, examples) == predict(expanded, examples) == expected
