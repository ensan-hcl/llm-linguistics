from workspace.exp_4.datasets.lexical_coverage import (
    DictionaryGrammar,
    LexicalToken,
    lexical_entries,
)
from workspace.exp_4.datasets.paradigms import InflectionParadigms
from workspace.exp_4.grammar import Grammar


def test_factored_desire_accepts_the_materialized_forms() -> None:
    base = Grammar()
    token = LexicalToken("植え", "植える", "動詞", "一般", "一般", "下一段")
    valency = {"植える": {"T"}}
    _, materialized = lexical_entries([token], base, valency, derive_verbs=True)
    _, factored = lexical_entries([token], base, valency, derive_verbs=True, desire="stem")
    paradigms = InflectionParadigms()
    _, compact = lexical_entries([token], base, valency, derive_verbs=True, paradigms=paradigms)
    materialized_grammar = DictionaryGrammar(materialized)
    factored_grammar = DictionaryGrammar(factored)
    compact_grammar = DictionaryGrammar(compact, paradigms=paradigms)

    materialized_words = {
        word for forms in materialized_grammar.surfaces.values() for word in forms
    }
    for grammar in (factored_grammar, compact_grammar):
        assert {word for forms in grammar.surfaces.values() for word in forms} == materialized_words

    for sentence, expected in (
        ("先生は花を植えたい。", True),
        ("先生は花を植えさせたくない。", True),
        ("先生は花を植えさせられました。", True),
        ("植えろ。", True),
        ("先生は花を植えさせるたい。", False),
    ):
        assert materialized_grammar.accepts(sentence) == expected
        assert factored_grammar.accepts(sentence) == expected
        assert compact_grammar.accepts(sentence) == expected
