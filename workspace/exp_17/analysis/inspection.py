from ..model import Grammar
from ..model.frames import licenses_frames
from ..model.patterns import surface_features
from ..model.polarity import licenses_polarity
from ..model.text import is_japanese


def inspect_sentence(grammar: Grammar, text: str) -> dict:
    polarity = licenses_polarity(text)
    frame = licenses_frames(text)
    parsed = grammar._parse(text)
    active_features = surface_features(text)
    features = grammar.base(text)
    literal = text in grammar.literal_repairs
    return {
        "text": text,
        "language": "ja" if is_japanese(text) else "en",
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
