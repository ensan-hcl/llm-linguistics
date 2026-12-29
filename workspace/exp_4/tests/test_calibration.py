from llm_linguistics.collection import Response
from workspace.exp_4.datasets.calibration import category, fit


def test_unknown_words_do_not_train_the_grammatical_rejection_bucket() -> None:
    predictions = {"known": 0.0, "unknown": 0.0, "heldout": 0.0}
    responses = [
        Response(
            "r1",
            "source",
            "operator_attested",
            "",
            {"known": False, "unknown": True, "heldout": False},
            "",
        )
    ]
    covered = {"known"}
    rates = fit({"known", "unknown"}, predictions, covered, responses)
    assert rates == {"accepted": 0.5, "rejected": 1 / 3, "unknown": 2 / 3}
    assert category("heldout", predictions, covered) == "unknown"
