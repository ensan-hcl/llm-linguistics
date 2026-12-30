from pathlib import Path

import pytest

from .compression import encode_groups, english_groups
from .storage import read_english


@pytest.mark.parametrize("layout", ["groups", "tags", "ordered"])
@pytest.mark.parametrize("blocking", ["none", "missing", "partial"])
def test_lexical_round_trip(tmp_path: Path, layout: str, blocking: str) -> None:
    lexicon = {
        "carry": ["V_BASE"],
        "carried": ["V_PART", "V_PAST"],
        "carries": ["V_SG"],
        "child": ["N_SG"],
        "children": ["N_PL"],
        "clean": ["ADJ", "V_BASE"],
        "cleaned": ["ADJ", "V_PART", "V_PAST"],
        "cleaning": ["ADJ", "V_ING"],
        "cleanly": ["ADVERB"],
        "cleans": ["V_SG"],
        "person": ["N_SG"],
    }
    groups, metadata, ids = english_groups(
        lexicon, 15, layout=layout, blocking=blocking, derivations=112
    )
    path = tmp_path / "lexicon.bin"
    path.write_bytes(encode_groups(groups, metadata, thorough=False, word_ids=ids))
    assert read_english(path) == lexicon
