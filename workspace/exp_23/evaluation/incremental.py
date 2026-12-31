from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.mdl import predict

from .archive import ROOT, package, sources
from .compare import errors, frozen_structural_sources, measure
from .lexical_encoding import ENGLISH, optimize_lexicon
from .observations import Corpus, through_exp22
from .repair_encoding import dictionary_repairs
from .source_bundle import CODECS, bundled_sources

ENTRY = ("separate", "Separate")
REPAIR_FILES = {
    "exact": ("repairs.bin",),
    "fingerprint": ("filter.bin", "vetoes.json", "filter_repair.py", "fingerprints.py"),
}
STAGE_SOURCES = ("bilingual", "mandarin", "realization.py", "repairs.py", "separate.py")


def preserved_archive(encoding: str) -> Path:
    suffix = "_fingerprint" if encoding == "fingerprint" else ""
    return ROOT / "archives" / f"preserved{suffix}.zip"


def repair_payload(encoding: str) -> dict[str, bytes]:
    with ZipFile(preserved_archive(encoding)) as archive:
        return {name: archive.read(f"theory/{name}") for name in REPAIR_FILES[encoding]}


def snapshot(*, recode_lexicon: bool = False) -> tuple[bytes, dict | None]:
    files = sources(STAGE_SOURCES)
    details = None
    if recode_lexicon:
        files[ENGLISH], details = optimize_lexicon(files[ENGLISH])
    return package(files, *ENTRY), details


def snapshot_sources(path: Path) -> dict[str, bytes]:
    with ZipFile(path) as archive:
        return {
            name.removeprefix("theory/"): archive.read(name)
            for name in archive.namelist()
            if name.startswith("theory/")
        }


def differences(corpus: Corpus, baseline: Sequence[bool], candidate: Sequence[bool]) -> dict:
    changed = [
        (lang, text, old, new)
        for (lang, text), old, new in zip(corpus.counts, baseline, candidate, strict=True)
        if old != new
    ]
    return {
        "texts": len(baseline),
        "count": len(changed),
        "examples": changed[:12],
    }


def materials(
    files: dict[str, bytes], codec: str, kind: str, payload: dict[str, bytes]
) -> tuple[bytes, bytes]:
    if kind == "exact_dictionary":
        files = files | {"repairs.py": (ROOT / "model" / "repairs.py").read_bytes()}
    encoded = files if codec == "plain" else bundled_sources(files, codec)
    return package(encoded, *ENTRY), package(encoded | payload, *ENTRY)


def stages(paths: Sequence[Path], output: Path) -> dict:
    if len({path.stem for path in paths} | {"preserved"}) != len(paths) + 1:
        raise ValueError("Use distinct checkpoint filenames and leave the preserved name reserved.")

    output.mkdir(parents=True, exist_ok=True)
    corpus = through_exp22()
    examples = list(corpus.counts)
    incumbent = frozen_structural_sources("preserved")
    files_by_stage = {"preserved": incumbent} | {
        path.stem: snapshot_sources(path) for path in paths
    }
    baseline = predict(package(incumbent, *ENTRY), examples)
    keys = errors(corpus, baseline)
    repaired = {
        kind: predict(preserved_archive(kind).read_bytes(), examples) for kind in REPAIR_FILES
    }
    dictionary, repair_details = dictionary_repairs(keys)
    payloads = {kind: repair_payload(kind) for kind in REPAIR_FILES}
    payloads["exact_dictionary"] = {"repairs.bin": dictionary}
    repaired["exact_dictionary"] = repaired["exact"]

    def evaluate(name: str) -> tuple[str, dict]:
        files = files_by_stage[name]
        candidate = baseline if name == "preserved" else predict(package(files, *ENTRY), examples)
        changed = differences(corpus, baseline, candidate)
        report = {"prerepair": changed, "variants": {}}
        if changed["count"]:
            return name, report
        for codec in ("plain", *CODECS):
            report["variants"][codec] = {}
            for kind, payload in payloads.items():
                base_bytes, corrected = materials(files, codec, kind, payload)
                report["variants"][codec][kind] = measure(
                    corpus, corrected, base_bytes, candidate, keys, repaired[kind]
                )
        return name, report

    with ThreadPoolExecutor(max_workers=3) as pool:
        reports = dict(pool.map(evaluate, files_by_stage))

    def select(encoding: str, allowed: set[str], artifact_name: str) -> dict:
        kinds = ("exact", "exact_dictionary") if encoding == "exact" else ("fingerprint",)
        candidates = (
            (score["mdl_bytes"], name != "preserved", name, codec, kind)
            for name in allowed
            for codec, variants in reports[name]["variants"].items()
            for kind, score in variants.items()
            if kind in kinds
        )
        _, _, name, codec, kind = min(candidates)
        prerepair, archive = materials(files_by_stage[name], codec, kind, payloads[kind])
        if predict(prerepair, examples) != baseline:
            raise ValueError(f"Selected {name} {codec} archive changed prerepair predictions.")
        if predict(archive, examples) != repaired[kind]:
            raise ValueError(f"Selected {name} {codec} archive changed corrected predictions.")
        artifact = output / artifact_name
        artifact.write_bytes(archive)
        return {"stage": name, "codec": codec, "repair_encoding": kind, "artifact": artifact.name}

    best = {
        kind: select(kind, set(files_by_stage), f"incremental_{kind}.zip") for kind in REPAIR_FILES
    }
    cooperative_stages = {
        name
        for name, files in files_by_stage.items()
        if "realization.py" in files and reports[name]["variants"]
    }
    shared = (
        {kind: select(kind, cooperative_stages, f"shared_{kind}.zip") for kind in REPAIR_FILES}
        if cooperative_stages
        else {}
    )
    return {
        "corpus_sha256": corpus.digest,
        "baseline_archive_sha256": sha256(preserved_archive("exact").read_bytes()).hexdigest(),
        "exact_dictionary": repair_details,
        "stages": reports,
        "selected": best,
        "selected_with_shared_realization": shared,
    }
