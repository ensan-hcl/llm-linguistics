from collections.abc import Sequence
from pathlib import Path

from llm_linguistics.mdl import Example, predict

from ..experiment.observations import Counts, through_exp16
from ..model.constructions import Construction
from ..model.text import is_japanese
from .archive import (
    PACKAGE,
    bundle_package,
    digest,
    encode_repairs,
    pack_model,
    repair_keys,
    replace_member,
    replace_repairs,
    rewrite,
)
from .lexical_repertoire import Repertoire, scope_archive, surface_vocabulary
from .lexicon_encoding import normalize_packing
from .scoring import consensus_errors, training_cost

REFERENCE = Path(__file__).with_name("exp17.zip")
REFERENCE_PACKAGE = "exp17_model"
REFERENCE_DIGEST = "8eaa8d5c57f3bfa482e00414716b7e8e328d17541cd39aedd44ea3719b5f25da"


def reference_archive() -> bytes:
    archive = REFERENCE.read_bytes()
    if digest(archive) != REFERENCE_DIGEST:
        raise ValueError("The exp17 reference archive changed.")
    return archive


def disable(archive: bytes, family: Construction) -> bytes:
    def change(_root: Path, entrypoints: dict[str, tuple[str, ...]]) -> None:
        entrypoints["text"] = (PACKAGE, "Grammar", family)

    return rewrite(archive, change)


def structural(archive: bytes, package: str) -> bytes:
    return replace_member(archive, f"{package}/flips.bin", encode_repairs(()))


def difference(before: set[str], after: set[str]) -> dict:
    fixed = before - after
    introduced = after - before
    return {
        "fixed": len(fixed),
        "introduced": len(introduced),
        "net_reduction": len(fixed) - len(introduced),
        "by_language": {
            language: {
                "fixed": sum(is_japanese(text) == japanese for text in fixed),
                "introduced": sum(is_japanese(text) == japanese for text in introduced),
            }
            for language, japanese in (("en", False), ("ja", True))
        },
        "fixed_examples": sorted(fixed)[:10],
        "introduced_examples": sorted(introduced)[:10],
    }


def measurements(
    archive: bytes,
    package: str,
    keys: set[str],
    counts: Counts,
    examples: Sequence[Example],
    vocabulary: set[str],
) -> dict:
    expected = predict(archive, examples)
    restricted = scope_archive(archive, package, vocabulary, Repertoire.VERBS_AND_NOUNS)
    models = {
        "zip": archive,
        "matched_full": normalize_packing(bundle_package(archive, package), package),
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


def compare(*, fit: bool) -> dict:
    history = through_exp16()
    counts = history.counts
    examples = [("text", text) for text in counts]
    previous = reference_archive()
    baseline = structural(previous, REFERENCE_PACKAGE)
    base_errors = consensus_errors(counts, predict(baseline, examples))
    source = pack_model()
    candidate = structural(source, PACKAGE)
    errors = consensus_errors(counts, predict(candidate, examples))
    fitted = replace_repairs(candidate, errors)
    if fit:
        from io import BytesIO
        from zipfile import ZipFile

        from .archive import FLIPS_MEMBER, MODEL

        with ZipFile(BytesIO(fitted)) as archive:
            (MODEL / "flips.bin").write_bytes(archive.read(FLIPS_MEMBER))
    elif source != fitted:
        raise ValueError("The exact repairs are out of date. Run compare --fit.")
    if repair_keys(fitted) != errors:
        raise ValueError("The packaged repairs differ from the individual corrections.")
    vocabulary = surface_vocabulary(counts)
    return {
        "corpus_sha256": history.digest,
        "texts": history.size[0],
        "judgments": history.size[1],
        "exp17": measurements(
            previous, REFERENCE_PACKAGE, base_errors, counts, examples, vocabulary
        ),
        "exp18": measurements(fitted, PACKAGE, errors, counts, examples, vocabulary),
        "change_from_exp17": difference(base_errors, errors),
        "construction_contributions": {
            family: difference(
                consensus_errors(counts, predict(disable(candidate, family), examples)), errors
            )
            for family in Construction
        },
    }
