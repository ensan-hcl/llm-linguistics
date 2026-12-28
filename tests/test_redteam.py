import json

from llm_linguistics.collection import record
from llm_linguistics.redteam import Proposal, freeze_challenge, score_challenge


def test_challenge_blinds_oracle_and_freezes_predictions(tmp_path):
    proposals = [
        Proposal("case", "A.", "B.", "secret theory argument", "red-a"),
        Proposal("case", "C.", "D.", "different argument", "red-b"),
        Proposal("duplicate", "Old.", "E.", "already observed", "red-a"),
    ]
    run = freeze_challenge(
        tmp_path,
        proposals,
        {"grammar": lambda sentence: float(sentence in {"A.", "B."})},
        active="grammar",
        revision="frozen",
        coverage=lambda sentence: sentence != "C.",
        previous=["Old."],
        seed=2,
        batch_size=2,
        language="en",
        variety="standard English",
    )
    assert len(run.items) == 4
    assert len(run.requests) == 2
    for request in run.requests:
        assert len(request.item_ids) == 2
        sentences = {item.sentence for item in run.items if item.id in request.item_ids}
        assert len(sentences & {"A.", "B."}) == 1
        assert len(sentences & {"C.", "D."}) == 1
        assert "secret theory" not in request.prompt
        assert "red-a" not in request.prompt
        assert "Old." not in request.prompt
        judgments = {
            item.id: item.sentence in {"A.", "C."}
            for item in run.items
            if item.id in request.item_ids
        }
        record(
            tmp_path,
            run,
            request.id,
            json.dumps(judgments),
            source_id=request.id,
            audit="operator_attested",
        )
    report = score_challenge(tmp_path)
    assert report["challenge"]["counterexamples"] == 2
    assert report["challenge"]["surface_covered_counterexamples"] == 1
    assert report["challenge"]["surface_gap_counterexamples"] == 1
    assert report["challenge"]["red_conjecture_disagreements"] == 0

    by_source = report["challenge"]["by_source"]
    assert by_source["red-a"]["theories"]["grammar"]["accuracy"] == 0.5
    assert by_source["red-a"]["theories"]["grammar"]["pair_accuracy"] == 0.0
