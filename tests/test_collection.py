import json

import pytest

from llm_linguistics.collection import load_responses, parse_answers, pending, prepare, record
from llm_linguistics.data import Item, Run


def test_requests_are_reproducible_and_blind(tmp_path):
    items = [Item("a", "A sentence.", "secret_condition"), Item("b", "Another.")]
    run = prepare(items, seed=42, repeats=3, batch_size=1)
    assert run == prepare(items, seed=42, repeats=3, batch_size=1)
    assert len(run.requests) == 6
    for trial in range(3):
        requests = [request for request in run.requests if request.trial == trial]
        assert sorted(item for request in requests for item in request.item_ids) == ["a", "b"]
        assert all("secret_condition" not in request.prompt for request in requests)
        assert all("Do not use any tools" in request.prompt for request in requests)
    run.save(tmp_path)
    assert Run.load(tmp_path) == run


@pytest.mark.parametrize("raw", ['{"a":true,"b":false}', '{"a":1}', '{"a":true,"a":false}', "{}"])
def test_invalid_response_is_rejected(raw):
    request = prepare([Item("a", "A.")]).requests[0]
    with pytest.raises(ValueError):
        parse_answers(request, raw)


def test_raw_observation_roundtrip_and_no_overwrite(tmp_path):
    run = prepare([Item("a", "A."), Item("b", "B.")])
    run.save(tmp_path)
    request = run.requests[0]
    raw = json.dumps({request.item_ids[0]: True})
    response = record(
        tmp_path, run, request.id, raw, source_id="agent-1", audit="operator_attested"
    )
    assert response.raw == raw
    assert load_responses(tmp_path, run) == [response]
    assert pending(tmp_path, run) == [run.requests[1]]
    with pytest.raises(FileExistsError):
        record(tmp_path, run, request.id, raw, source_id="agent-2", audit="operator_attested")


def test_japanese_prompt_and_minimal_pairs_are_separated():
    items = [Item(f"i{i}", f"文{i}。") for i in range(12)]
    groups = {item.id: str(index // 2) for index, item in enumerate(items)}
    run = prepare(
        items,
        language="ja",
        variety="現代標準日本語",
        repeats=2,
        batch_size=4,
        separate_groups=groups,
    )
    assert len(run.requests) == 6
    for trial in range(2):
        requests = [request for request in run.requests if request.trial == trial]
        assert sorted(key for request in requests for key in request.item_ids) == sorted(groups)
        for request in requests:
            assert len(request.item_ids) <= 4
            assert len({groups[key] for key in request.item_ids}) == len(request.item_ids)
            assert "自身の言語的直観" in request.prompt
            assert "現代標準日本語" in request.prompt
