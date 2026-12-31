from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

from llm_linguistics.collection import DEFAULT_MODEL, prepare
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.mdl import Example, predict

from .evaluation.archive import ROOT
from .sampling import VARIETY, sample

ROUNDS = 20
FOCI = (
    "nominal",
    "argument",
    "question",
    "relative",
    "negation",
    "predication",
    "nominal",
    "question",
    "argument",
    "negation",
    "relative",
    "predication",
    "nominal",
    "argument",
    "relative",
    "question",
    "predication",
    "negation",
    "nominal",
    "argument",
)


def freeze(
    number: int, history: Mapping[Example, object], archive: bytes, reference: bytes
) -> Path:
    directory = ROOT / "rounds" / f"round_{number:03}"
    directory.mkdir(parents=True, exist_ok=True)
    runs = {}
    for lang, variety in VARIETY.items():
        path = directory / lang
        if (path / "manifest.json").exists():
            runs[lang] = Run.load(path)
        else:
            items = sample(
                lang,
                number,
                [text for language, text in history if language == lang],
                FOCI[number - 1],
            )
            runs[lang] = prepare(
                items, backend="codex", language=lang, variety=variety, seed=250_000 + number
            )
    examples = [(lang, item.sentence) for lang, run in runs.items() for item in run.items]
    if len(examples) != len(set(examples)) or any(example in history for example in examples):
        raise ValueError(f"Repeated observation in round {number}.")
    before = directory / "before.zip"
    saved = before.read_bytes() if before.exists() else archive
    predictions = predict(saved, examples)
    if saved != archive and predict(archive, examples) != predictions:
        raise ValueError(f"The incumbent predictions changed after freezing round {number}.")
    if not before.exists():
        before.write_bytes(saved)
    report = {
        "focus": FOCI[number - 1],
        "archive_sha256": sha256(saved).hexdigest(),
        "reference_sha256": sha256(reference).hexdigest(),
        "manifest_sha256": {
            lang: sha256("\0".join(request.prompt for request in run.requests).encode()).hexdigest()
            for lang, run in runs.items()
        },
        "predictions": dict(
            zip(
                (item.id for run in runs.values() for item in run.items),
                predictions,
                strict=True,
            )
        ),
        "reference_predictions": dict(
            zip(
                (item.id for run in runs.values() for item in run.items),
                predict(reference, examples),
                strict=True,
            )
        ),
    }
    prediction_path = directory / "predictions.json"
    if prediction_path.exists() and read_json(prediction_path) != report:
        raise ValueError(f"Prediction drift in round {number}.")
    if not prediction_path.exists():
        write_json(prediction_path, report)
    for lang, run in runs.items():
        if (run.model, run.effort, run.backend, run.batch_size, run.repeats) != (
            DEFAULT_MODEL,
            "low",
            "codex",
            1,
            1,
        ):
            raise ValueError("Expected an audited singleton Terra run.")
        path = directory / lang
        if not (path / "manifest.json").exists():
            path.mkdir(exist_ok=True)
            run.save(path)
    return directory
