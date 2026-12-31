from ..model import Grammar, japanese
from ..model.frames import JA_CASE_BOUNDARY, licenses_frames
from ..model.polarity import licenses_polarity
from ..model.text import is_japanese, japanese_clause_text
from .trees import english_tree


def inspect_sentence(grammar: Grammar, text: str, *, include_tree: bool = False) -> dict:
    polarity = licenses_polarity(text)
    frame = licenses_frames(text)
    parsed = grammar._parse(text)
    structural = polarity and frame and parsed
    literal = text in grammar.literal_repairs
    in_japanese = is_japanese(text)
    result = {
        "text": text,
        "language": "ja" if in_japanese else "en",
        "raw_parse": parsed,
        "polarity_licensed": polarity,
        "frame_licensed": frame,
        "structural": structural,
        "matching_surface_patterns": [],
        "with_surface_patterns": structural,
        "literal_repair": literal,
        "prediction": structural ^ literal,
    }
    if include_tree:
        if in_japanese:
            result.update(inspect_japanese_clauses(text))
        else:
            result["tree"] = english_tree(grammar.english, text)
    return result


def inspect_japanese_clauses(text: str) -> dict:
    clause_text = japanese_clause_text(text)
    matches = [
        {"constraint": name, "text": match[0]}
        for name, rule in japanese.CLAUSE_CONSTRAINTS.items()
        if (match := rule.search(clause_text))
    ]
    return {
        "clause_segments": [segment for segment in JA_CASE_BOUNDARY.split(clause_text) if segment],
        "clause_constraint_matches": matches,
    }
