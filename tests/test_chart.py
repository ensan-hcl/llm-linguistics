from llm_linguistics.chart import Derivation, derive, first_characters, index_lexicon, recognize


def test_derivation_records_a_segmented_word_and_an_empty_constituent() -> None:
    rules = {"ROOT": [("EMPTY", "@WORD")], "EMPTY": [()]}
    lexicon = {"WORD": {"a", "ab"}}
    assert derive("ab", rules, lexicon) == Derivation(
        "ROOT", 0, 2, (Derivation("EMPTY", 0, 0), Derivation("@WORD", 0, 2))
    )
    assert derive("abc", rules, lexicon) is None


def test_nullable_and_recursive_rules_with_ambiguous_segmentation() -> None:
    rules = {"ROOT": [("A", "B")], "A": [(), ("A", "@a")], "B": [("b",)]}
    lexicon = {"a": {"a", "aa"}}
    assert recognize("b", rules, lexicon)
    assert recognize("aaaab", rules, lexicon)
    assert not recognize("aaaa", rules, lexicon)
    assert not recognize("ba", rules, lexicon)
    first = first_characters(rules, lexicon)
    for sentence in ("b", "aaaab", "aaaa", "ba", ""):
        assert recognize(sentence, rules, lexicon, first=first) == recognize(
            sentence, rules, lexicon
        )


def test_lexical_index_preserves_character_and_empty_matches() -> None:
    rules = {"ROOT": [("@a", "@b")]}
    lexicon = {"a": {"", "母", "母親"}, "b": {"", "親"}}
    lex_index = index_lexicon(lexicon)
    for sentence in ("", "母", "親", "母親", "母親親", "父"):
        assert recognize(sentence, rules, lexicon, lexical_index=lex_index) == recognize(
            sentence, rules, lexicon
        )
