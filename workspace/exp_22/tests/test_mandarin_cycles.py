from collections import Counter

from llm_linguistics.mdl import predict
from workspace.exp_22.cycle import package
from workspace.exp_22.grammar import DEFAULT, GROUPS, structural
from workspace.exp_22.sampling import freeze_batch


def test_feature_specialization_preserves_predictions_and_exact_repairs() -> None:
    features = ("ba-affected", "bei-agentless", "class-agreement", "gap-relative")
    texts = (
        "老师把那一封信看完了。",
        "老师把那一封信看。",
        "那一封信被拿走了。",
        "老师看了一封信。",
        "老师看了一本信。",
    )
    expected = [True, False, True, True, False]
    assert [structural(features, text) for text in texts] == expected
    assert predict(package(features, []), [("zh", text) for text in texts]) == expected
    expected[4] = True
    assert predict(package(features, [texts[4]]), [("zh", text) for text in texts]) == expected


def test_batches_use_unseen_pairs_and_cover_each_family() -> None:
    seen = set()
    features = tuple(sorted(DEFAULT))
    error_counts: dict[str, Counter[str]] = {family: Counter() for family in GROUPS}
    first = freeze_batch(1, seen, features, error_counts)
    second = freeze_batch(2, seen, features, error_counts)
    assert len(first) == len(second) == 100
    assert len(seen) == 200
    for batch in (first, second):
        assert {item.condition.split("/")[0] for item in batch} == set(GROUPS)
        assert all(
            left.condition == right.condition
            for left, right in zip(batch[::2], batch[1::2], strict=True)
        )


def test_later_candidates_distinguish_ellipsis_location_and_duration() -> None:
    assert structural(("classifier-ellipsis",), "司机找到了那份。")
    assert structural(("locative-question",), "研究员在哪儿休息？")
    assert structural(("aspect-give", "bare-dem"), "老师给了司机那张照片。")
    assert structural(("event-location",), "记者在办公室休息。")
    assert not structural(("event-location",), "记者在办公室到达。")


def test_relative_modifiers_and_duration_use_predicate_structure() -> None:
    assert structural(("shared-clause-modifiers",), "护士看了画家已经看过的椅子。")
    assert structural(("activity-duration",), "记者休息了三个小时。")
    assert not structural(("activity-duration",), "记者到达了三个小时。")


def test_matrix_polar_marking_is_distinct_from_an_embedded_alternative() -> None:
    features = ("bare-dem", "polar-anot-a", "shared-clause-modifiers", "topic", "wh-no-ma")
    assert structural(features, "他看不看那本书？")
    assert not structural(features, "他看不看那本书吗？")
    assert structural(features, "她问老师看不看那本书吗？")
