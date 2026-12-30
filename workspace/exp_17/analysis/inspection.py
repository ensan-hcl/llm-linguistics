from re import Pattern

from ..model import Grammar, japanese
from ..model.frames import JA_CASE_BOUNDARY, licenses_frames
from ..model.patterns import surface_features
from ..model.polarity import licenses_polarity
from ..model.text import is_japanese, japanese_clause_text
from .trees import english_tree


def inspect_sentence(grammar: Grammar, text: str, *, include_tree: bool = False) -> dict:
    polarity = licenses_polarity(text)
    frame = licenses_frames(text)
    parsed = grammar._parse(text)
    active_features = surface_features(text)
    features = grammar.base(text)
    literal = text in grammar.literal_repairs
    in_japanese = is_japanese(text)
    result = {
        "text": text,
        "language": "ja" if in_japanese else "en",
        "raw_parse": parsed,
        "polarity_licensed": polarity,
        "frame_licensed": frame,
        "structural": polarity and frame and parsed,
        "matching_surface_patterns": [
            {"feature": pattern, "answer": answer}
            for pattern, answer in grammar.patterns
            if pattern in active_features
        ],
        "with_surface_patterns": features,
        "literal_repair": literal,
        "prediction": features ^ literal,
    }
    if include_tree:
        if in_japanese:
            result.update(inspect_japanese_clauses(text))
        else:
            result["tree"] = english_tree(grammar.english, text)
    return result


def inspect_japanese_clauses(text: str) -> dict:
    clause_text = japanese_clause_text(text)
    names = {rule: name for name, rule in vars(japanese).items() if isinstance(rule, Pattern)}
    matches = []
    for rule in japanese.CLAUSE_CONSTRAINTS:
        match = rule.search(clause_text)
        if match:
            matches.append({"constraint": names[rule], "text": match[0]})
    return {
        "clause_segments": [segment for segment in JA_CASE_BOUNDARY.split(clause_text) if segment],
        "clause_constraint_matches": matches,
    }
