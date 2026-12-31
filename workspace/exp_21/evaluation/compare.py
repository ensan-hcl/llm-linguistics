from collections.abc import Sequence
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.mdl import Example, predict

from ..experiment.observations import Counts, through_exp16
from ..model.storage import decode_groups
from ..model.text import is_japanese
from .archive import (
    FLIPS_MEMBER,
    MODEL,
    PACKAGE,
    bundle_package,
    digest,
    encode_repairs,
    pack_model,
    replace_member,
    replace_repairs,
)
from .lexical_repertoire import Repertoire, scope_archive, surface_vocabulary
from .lexicon_encoding import normalize_packing
from .scoring import consensus_errors, training_cost

EXPERIMENT = "exp21"
BASELINES = (
    ("exp17", "exp17_model", "8eaa8d5c57f3bfa482e00414716b7e8e328d17541cd39aedd44ea3719b5f25da"),
    ("exp20", "exp20_model", "6d992c19817f130c7e387e7ee5e5b09bfef9b3fdcfcbc634e3871dada6c5b2e4"),
)


def read_reference(name: str, checksum: str) -> bytes:
    archive = Path(__file__).with_name(f"{name}.zip").read_bytes()
    if digest(archive) != checksum:
        raise ValueError(f"The frozen {name} archive changed.")
    return archive


def structural(archive: bytes, package: str) -> bytes:
    return replace_member(archive, f"{package}/flips.bin", encode_repairs(()))


def difference(before: set[str], after: set[str]) -> dict:
    fixed = before - after
    introduced = after - before
    result = {}
    for language, japanese in (("en", False), ("ja", True)):
        old = sorted(text for text in fixed if is_japanese(text) == japanese)
        new = sorted(text for text in introduced if is_japanese(text) == japanese)
        result[language] = {
            "fixed": len(old),
            "introduced": len(new),
            "net_reduction": len(old) - len(new),
            "fixed_examples": old[:10],
            "introduced_examples": new[:10],
        }
    return result


def measurements(
    archive: bytes,
    package: str,
    keys: set[str],
    counts: Counts,
    examples: Sequence[Example],
    vocabulary: set[str],
) -> dict:
    expected = predict(archive, examples)
    bundled = bundle_package(archive, package)
    restricted = scope_archive(archive, package, vocabulary, Repertoire.VERBS_AND_NOUNS)
    models = {
        "zip": archive,
        "matched_full": normalize_packing(bundled, package),
        "matched_verbs_nouns": normalize_packing(bundle_package(restricted, package), package),
    }
    scores = {}
    for name, model in models.items():
        answers = expected if name == "zip" else predict(model, examples)
        if answers != expected:
            raise ValueError(f"The {name} comparison altered the model's predictions.")
        scores[name] = training_cost(len(model), counts, answers)
    return {
        "archive_sha256": digest(archive),
        "mdl_bytes": scores,
        "exact_repairs": len(keys),
        "english_repairs": sum(not is_japanese(text) for text in keys),
        "japanese_repairs": sum(map(is_japanese, keys)),
    }


def stored_repairs(archive: bytes, package: str) -> set[str]:
    with ZipFile(BytesIO(archive)) as source:
        (keys,), _ = decode_groups(source.read(f"{package}/flips.bin"))
    return set(keys)


def compare(*, fit: bool, output: Path | None = None) -> dict:
    history = through_exp16()
    counts = history.counts
    examples = [("text", text) for text in counts]
    vocabulary = surface_vocabulary(counts)
    results = {}
    errors_by_model = {}
    for name, package, checksum in BASELINES:
        archive = read_reference(name, checksum)
        errors = consensus_errors(counts, predict(structural(archive, package), examples))
        if stored_repairs(archive, package) != errors:
            raise ValueError(f"The {name} archive has stale exact repairs.")
        results[name] = measurements(archive, package, errors, counts, examples, vocabulary)
        errors_by_model[name] = errors

    source = pack_model()
    candidate = structural(source, PACKAGE)
    errors = consensus_errors(counts, predict(candidate, examples))
    fitted = replace_repairs(candidate, errors)
    if fit:
        with ZipFile(BytesIO(fitted)) as archive:
            (MODEL / "flips.bin").write_bytes(archive.read(FLIPS_MEMBER))
    elif source != fitted:
        raise ValueError("The exact repairs are out of date. Run compare --fit.")
    if stored_repairs(fitted, PACKAGE) != errors:
        raise ValueError("The candidate's archive changed its exact repairs.")
    if output is not None:
        output.write_bytes(fitted)
    results[EXPERIMENT] = measurements(fitted, PACKAGE, errors, counts, examples, vocabulary)
    errors_by_model[EXPERIMENT] = errors
    names = tuple(results)
    return {
        "corpus_sha256": history.digest,
        "texts": history.size[0],
        "judgments": history.size[1],
        "models": results,
        "transitions": {
            f"{before}_to_{after}": difference(errors_by_model[before], errors_by_model[after])
            for before, after in zip(names, names[1:], strict=False)
        },
    }
