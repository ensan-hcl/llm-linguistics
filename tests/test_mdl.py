from pathlib import Path

import pytest

from llm_linguistics.mdl import apply_corrections, encode_corrections, pack_theory, predict


def test_theory_and_corrections_reconstruct_ordered_judgments(tmp_path: Path) -> None:
    (tmp_path / "theory.py").write_text(
        "from pathlib import Path\n"
        "class Grammar:\n"
        "    def accepts(self, sentence):\n"
        "        return sentence == Path('lexicon.txt').read_text()\n"
    )
    (tmp_path / "lexicon.txt").write_text("yes")
    files = ("theory.py", "lexicon.txt")
    entrypoints = {"en": ("theory", "Grammar")}
    archive = pack_theory(tmp_path, files, entrypoints)
    assert archive == pack_theory(tmp_path, reversed(files), entrypoints)
    examples = [("en", "yes"), ("en", "no")] * 5
    predictions = predict(archive, examples)
    assert predictions == [True, False] * 5

    # Multiple responses to the same sentence can disagree, including across bytes.
    observed = [False, True, True, False, True, False, True, True, False, True]
    corrections = encode_corrections(predictions, observed)
    assert apply_corrections(predictions, corrections) == observed
    with pytest.raises(ValueError, match="judgment slots"):
        apply_corrections(predictions[:8], corrections)
