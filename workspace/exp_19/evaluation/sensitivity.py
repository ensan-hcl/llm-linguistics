import bz2
import json
from pathlib import Path

from llm_linguistics.mdl import predict

from ..experiment.observations import through_exp16
from .archive import PACKAGE, pack_model, replace_member, replace_repairs, rewrite
from .compare import record, select_mode, structural
from .scoring import consensus_errors

STRENGTH_DECODER = """import bz2
import json
from pathlib import Path

from .repair_codec import read_groups
from .signals import language_of, signals, surface_units

ROOT = Path(__file__).resolve().parent


class Grammar:
    def __init__(self):
        self.field = json.loads(bz2.decompress((ROOT / 'field.bz2').read_bytes()))
        (keys,), _ = read_groups(ROOT / 'flips.bin')
        self.repairs = frozenset(keys)

    def accepts(self, text):
        language = language_of(text)
        model = self.field[language]
        units = surface_units(text, language)
        strength = 4 * sum(model['weights'].get(key, 0) for key in signals(units, language))
        return (strength >= model['absolute_threshold']) ^ (text in self.repairs)
"""


def trim_competition(archive: bytes) -> bytes:
    def update(root: Path, _entrypoints: dict[str, tuple[str, ...]]) -> None:
        module = root / PACKAGE
        (module / "field.py").unlink()
        (module / "__init__.py").write_text(STRENGTH_DECODER)
        signals = module / "signals.py"
        remaining = signals.read_text().split("\n\ndef edit_choices(")[0]
        start = remaining.index("\nEDIT_GROUPS = {")
        stop = remaining.index("\n\ndef language_of(", start)
        signals.write_text(remaining[:start] + remaining[stop:] + "\n")
        field = module / "field.bz2"
        data = json.loads(bz2.decompress(field.read_bytes()))
        trimmed = {
            language: {key: values[key] for key in ("weights", "absolute_threshold")}
            for language, values in data.items()
        }
        field.write_bytes(
            bz2.compress(json.dumps(trimmed, ensure_ascii=False, separators=(",", ":")).encode())
        )

    return rewrite(archive, update)


def compare_sensitivity(wide_field: Path) -> dict:
    history = through_exp16()
    counts = history.counts
    examples = [("text", text) for text in counts]
    candidate = structural(pack_model(), PACKAGE)
    lean = trim_competition(candidate)
    strength = predict(lean, examples)
    if predict(select_mode(candidate, "absolute"), examples) != strength:
        raise ValueError("Trimming the unused competition code changed predictions.")
    wide = replace_member(candidate, f"{PACKAGE}/field.bz2", wide_field.read_bytes())
    result = {}
    for name, archive, outputs in (
        ("strength_trimmed", lean, strength),
        ("wider_exp19", wide, predict(wide, examples)),
    ):
        fitted = replace_repairs(archive, consensus_errors(counts, outputs))
        result[name] = record(fitted, PACKAGE, counts)
    return result
