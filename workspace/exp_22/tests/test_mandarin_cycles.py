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
