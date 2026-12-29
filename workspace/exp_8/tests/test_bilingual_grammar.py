from pathlib import Path

import pytest

from workspace.exp_8.grammar import Language, grammar
from workspace.exp_8.syntax import Syntax


@pytest.mark.parametrize(("head_final", "expected"), [(False, ("V", "NP")), (True, ("NP", "V"))])
def test_argument_order_in_shared_frame(tmp_path: Path, head_final: bool, expected: tuple) -> None:
    source = tmp_path / "grammar.cfg"
    source.write_text("[predicates frame]\n{frame} => V / NP\n")
    syntax = Syntax(source, head_final=head_final, frame=("CLAUSE", "EMBEDDED"))
    syntax.expand("predicates")
    assert syntax.rules == {"CLAUSE": [expected], "EMBEDDED": [expected]}


@pytest.mark.parametrize(
    ("language", "accepted", "unaccepted"),
    [
        ("en", 'The editor said, "Read the report."', 'The editor said, "Reads the report."'),
        (
            "en",
            "Which book did the editor expect her to read?",
            "Which book did the editor expect her to read it?",
        ),
        ("ja", "母は本を読み、兄は新しい本がほしい。", "何も読んだ人は帰らなかった。"),
        ("ja", "学生が公園で十五人走った。", "学生が公園で十五匹走った。"),
    ],
)
def test_bilingual_front_end(language: Language, accepted: str, unaccepted: str) -> None:
    model = grammar(language)
    assert model.segmentable(accepted)
    assert model.segmentable(unaccepted)
    assert model.accepts(accepted)
    assert not model.accepts(unaccepted)
