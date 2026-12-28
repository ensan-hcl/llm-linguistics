from llm_linguistics.chart import recognize


def test_nullable_and_recursive_rules_with_ambiguous_segmentation() -> None:
    rules = {"ROOT": [("A", "B")], "A": [(), ("A", "@a")], "B": [("b",)]}
    lexicon = {"a": {"a", "aa"}}
    assert recognize("b", rules, lexicon)
    assert recognize("aaaab", rules, lexicon)
    assert not recognize("aaaa", rules, lexicon)
    assert not recognize("ba", rules, lexicon)
