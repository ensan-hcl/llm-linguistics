from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.mdl import predict

from ..experiment.observations import Counts, through_exp16
from ..model.repair_codec import decode_groups
from ..model.signals import language_of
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
    rewrite,
)
from .lexicon_encoding import normalize_packing
from .scoring import consensus_errors, training_cost

REFERENCE = Path(__file__).with_name("exp17.zip")
REFERENCE_PACKAGE = "exp17_model"
REFERENCE_DIGEST = "8eaa8d5c57f3bfa482e00414716b7e8e328d17541cd39aedd44ea3719b5f25da"


def reference_archive() -> bytes:
    archive = REFERENCE.read_bytes()
    if digest(archive) != REFERENCE_DIGEST:
        raise ValueError("The saved exp17 reference changed.")
    return archive


def structural(archive: bytes, package: str) -> bytes:
    return replace_member(archive, f"{package}/flips.bin", encode_repairs(()))


def select_mode(archive: bytes, mode: str) -> bytes:
    def change(_root: Path, entrypoints: dict[str, tuple[str, ...]]) -> None:
        entrypoints["text"] = (PACKAGE, "Grammar", mode)

    return rewrite(archive, change)


def record(archive: bytes, package: str, counts: Counts) -> dict:
    examples = [("text", text) for text in counts]
    answers = predict(archive, examples)
    bundled = bundle_package(archive, package)
    matched = (
        normalize_packing(bundled, package)
        if package == REFERENCE_PACKAGE
        else replace_member(
            bundled, f"{package}/flips.bin", encode_repairs(archive_repairs(archive, package))
        )
    )
    if predict(matched, examples) != answers:
        raise ValueError("Matching the archive encoding changed the predictions.")
    with ZipFile(BytesIO(archive)) as source:
        repairs = source.getinfo(f"{package}/flips.bin").compress_size
        parameters = sum(
            info.compress_size
            for info in source.infolist()
            if info.filename.endswith(("/field.bz2", "/en.bin"))
        )
        code = sum(
            info.compress_size for info in source.infolist() if info.filename.endswith(".py")
        )
    keys = archive_repairs(archive, package)
    return {
        "sha256": digest(archive),
        "zip_mdl_bytes": training_cost(len(archive), counts, answers),
        "matched_mdl_bytes": training_cost(len(matched), counts, answers),
        "zip_source_bytes": code,
        "zip_parameter_bytes": parameters,
        "zip_repair_bytes": repairs,
        "exact_repairs": len(keys),
        "repairs_by_language": {
            language: sum(language_of(text) == language for text in keys)
            for language in ("en", "ja")
        },
    }


def archive_repairs(archive: bytes, package: str) -> set[str]:
    with ZipFile(BytesIO(archive)) as source:
        (keys,), _ = decode_groups(source.read(f"{package}/flips.bin"))
    return set(keys)


def compare(*, fit: bool) -> dict:
    history = through_exp16()
    counts = history.counts
    examples = [("text", text) for text in counts]
    base = reference_archive()
    pure = structural(pack_model(), PACKAGE)
    result = {
        "corpus_sha256": history.digest,
        "texts": history.size[0],
        "judgments": history.size[1],
        "exp17": record(base, REFERENCE_PACKAGE, counts),
    }
    for name, archive in (
        ("exp19", pure),
        ("strength_without_competition", select_mode(pure, "absolute")),
        ("pure_stability", select_mode(pure, "stability")),
    ):
        corrections = consensus_errors(counts, predict(archive, examples))
        fitted = replace_repairs(archive, corrections)
        if name == "exp19":
            if fit:
                with ZipFile(BytesIO(fitted)) as source:
                    (MODEL / "flips.bin").write_bytes(source.read(FLIPS_MEMBER))
            elif fitted != pack_model():
                raise ValueError("The saved exact repairs differ from the fitted repairs.")
        result[name] = record(fitted, PACKAGE, counts)
    current = archive_repairs(pack_model(), PACKAGE)
    old = archive_repairs(base, REFERENCE_PACKAGE)
    result["repair_changes"] = {"removed": len(old - current), "introduced": len(current - old)}
    return result
