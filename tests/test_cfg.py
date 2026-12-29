from llm_linguistics.cfg import quotient
from llm_linguistics.chart import recognize


def test_quotient_prunes_and_merges_recursive_alternatives() -> None:
    rules = {
        "ROOT": [("First",), ("Second",), ("Dead",)],
        "First": [("First", "ね"), ("犬",)],
        "Second": [("Second", "ね"), ("@dog",)],
        "Dead": [("@absent",)],
        "Unreachable": [("猫",)],
    }
    lexicon = {"dog": {"犬"}}
    result = quotient(rules, lexicon)
    assert result.aliases == {"Second": "First"}
    assert result.dead == ("Dead",)
    assert result.unreachable == ("Unreachable",)
    for sentence in ("", "犬", "犬ね", "犬ねね", "犬猫", "猫"):
        assert recognize(sentence, result.rules, result.lexicon) == recognize(
            sentence, rules, lexicon
        )


def test_unproductive_root_is_still_a_nonterminal() -> None:
    result = quotient({"ROOT": [("ROOT",)]}, {})
    assert result.rules == {"ROOT": []}
    assert not recognize("ROOT", result.rules, result.lexicon)
