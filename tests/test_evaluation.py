import json

import pytest

from llm_linguistics.collection import prepare, record
from llm_linguistics.data import Item
from llm_linguistics.evaluation import evaluate


def test_repeated_judgments_are_scored_and_partial_runs_are_explicit(tmp_path):
    run = prepare([Item("a", "A."), Item("b", "B.")], repeats=2, batch_size=2)
    predictions = {"rule": {"a": 1, "b": 0}, "probabilistic": {"a": 0.5, "b": 0}}
    responses = [
        record(
            tmp_path,
            run,
            request.id,
            json.dumps({"a": request.trial == 0, "b": False}),
            source_id=f"agent-{request.trial}",
            audit="operator_attested",
        )
        for request in run.requests
    ]
    result = evaluate(run, responses, predictions)
    assert result["items"]["a"] == {"n": 2, "grammaticality": 0.5}
    assert result["theories"]["rule"]["accuracy"] == 0.75
    assert result["theories"]["rule"]["brier"] == 0.25
    assert result["theories"]["probabilistic"]["brier"] == 0.125
    assert result["theories"]["rule"]["residual_bits"] is None
    assert result["theories"]["rule"]["zero_probability_judgments"] == 1
    assert result["theories"]["probabilistic"]["residual_bits"] == 2
    mdl = evaluate(run, responses, predictions, description_bits={"rule": 1, "probabilistic": 3})
    assert mdl["theories"]["probabilistic"]["total_bits"] == 5
    with pytest.raises(ValueError, match="incomplete"):
        evaluate(run, responses[:1], predictions)
    partial = evaluate(run, responses[:1], predictions, allow_partial=True)
    assert partial["coverage"]["judgments"] == 2
    assert partial["coverage"]["expected_judgments"] == 4
    with pytest.raises(ValueError, match="prediction IDs"):
        evaluate(run, responses, {"incomplete": {"a": 1}})
