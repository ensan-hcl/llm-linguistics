from workspace.exp_17.evaluation.lexical_repertoire import (
    Repertoire,
    decoded_categories,
    restrict_lexicon,
)
from workspace.exp_17.evaluation.lexicon_encoding import encode_indexed_words, indexed_words
from workspace.exp_17.model.storage import VERB_PAST


def test_restricting_repertoire_keeps_irregular_past_without_regularizing_it() -> None:
    tags = ["V_BASE", "V_PAST", "V_PART", "ADJ"]
    base, past, participle, adjective = (1 << index for index in range(len(tags)))
    original = encode_indexed_words(
        {"buy": base, "buyed": past | participle, "bought": past | participle, "hefty": adjective},
        {"tags": tags, "morph": VERB_PAST},
    )

    restricted = restrict_lexicon(original, {"buy"}, Repertoire.VERBS)
    words, metadata = indexed_words(restricted)
    assert decoded_categories(words, metadata) == {"buy": base, "bought": past | participle}
