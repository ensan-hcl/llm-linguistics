import bz2
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..model.signals import language_of
from .learn import Settings, fit_field
from .observations import through_exp16

MODEL = Path(__file__).resolve().parents[1] / "model"
PROFILES = {
    "compact": {"en": Settings(4000), "ja": Settings(256)},
    "wide": {"en": Settings(7500), "ja": Settings(4500)},
    "abstract": {"en": Settings(3500, abstract=True), "ja": Settings(3500, abstract=True)},
}


def train(profile: str, output: Path = MODEL / "field.bz2") -> dict:
    history = through_exp16()
    languages = ("en", "ja")
    data: dict[str, list[tuple[str, bool]]] = {language: [] for language in languages}
    for text, votes in history.counts.items():
        if len(votes) == 1:
            data[language_of(text)].append((text, next(iter(votes))))
    settings = PROFILES[profile]
    with ProcessPoolExecutor(max_workers=len(languages)) as pool:
        results = dict(
            zip(
                languages,
                pool.map(fit_field, data.values(), languages, settings.values()),
                strict=True,
            )
        )
    summary = {
        language: {
            "contrast_pairs": model.pop("training_pairs"),
            "features": len(model["weights"]),
            "absolute_training_errors": model.pop("absolute_training_errors"),
        }
        for language, model in results.items()
    }
    output.write_bytes(
        bz2.compress(
            json.dumps(results, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        )
    )
    return summary
