import bz2
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import fsum, log2
from pathlib import Path
from zipfile import ZipFile

from llm_linguistics.mdl import predict

from .archive import ROOT, package
from .hypotheses import STAGES, structural_sources
from .observations import LANGUAGES, through_exp22
from .source_bundle import CODECS, bundled_sources

ENTRY = ("separate", "Separate")
REPAIRS = {
    "exact": ("repairs.bin",),
    "fingerprint": ("filter.bin", "vetoes.json", "filter_repair.py", "fingerprints.py"),
}


def compare(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    corpus = through_exp22()
    examples = list(corpus.counts)
    references = {kind: ROOT / "reference" / f"incremental_{kind}.zip" for kind in REPAIRS}
    payloads = {}
    for kind, members in REPAIRS.items():
        with ZipFile(references[kind]) as archive:
            payloads[kind] = {name: archive.read(f"theory/{name}") for name in members}
    with ZipFile(references["fingerprint"]) as archive:
        fingerprint_decoder = json.loads(bz2.decompress(archive.read("theory/sources.bin")))[
            "repairs"
        ]

    def encode(files: dict[str, bytes], codec: str, kind: str) -> dict[str, bytes]:
        if kind == "fingerprint":
            files = files | {"repairs.py": fingerprint_decoder.encode()}
        return files if codec == "plain" else bundled_sources(files, codec)

    baseline = structural_sources("baseline")
    original = package(baseline, *ENTRY)

    with ThreadPoolExecutor(max_workers=3) as pool:
        base, exact, fingerprint = pool.map(
            lambda archive: predict(archive, examples),
            (original, *(path.read_bytes() for path in references.values())),
        )
    if exact != fingerprint:
        raise ValueError("Reference archives disagree on the observation corpus.")

    repairs: Counter[str] = Counter()
    residuals = []
    for (key, votes), raw, repaired in zip(corpus.counts.items(), base, exact, strict=True):
        if type(raw) is not bool or type(repaired) is not bool or not votes[repaired]:
            raise ValueError(f"Invalid decision for {key!r}.")
        if len(votes) == 1:
            if raw != repaired:
                repairs[key[0]] += 1
        else:
            if raw != repaired:
                raise ValueError(f"A mixed judgment was incorrectly repaired for {key!r}.")
            residuals.append(-log2(votes[repaired] / votes.total()))
    residual = fsum(residuals) / 8

    def measure(stage: str) -> tuple[str, dict]:
        files = structural_sources(stage)
        candidate = base if stage == "baseline" else predict(package(files, *ENTRY), examples)
        differences = [
            [lang, text, before, after]
            for (lang, text), before, after in zip(examples, base, candidate, strict=True)
            if before != after
        ]
        sizes = {}
        if not differences:
            for codec in ("plain", *CODECS):
                sizes[codec] = {
                    kind: len(package(encode(files, codec, kind) | payload, *ENTRY))
                    for kind, payload in payloads.items()
                }
        return stage, {
            "prerepair_differences": len(differences),
            "by_language": {
                lang: sum(item[0] == lang for item in differences) for lang in LANGUAGES
            },
            "difference_examples": differences[:12],
            "zip_bytes_by_codec": sizes,
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        stages = dict(pool.map(measure, ("baseline", *STAGES)))

    for kind, archive in references.items():
        repack = package(encode(baseline, "bz2", kind) | payloads[kind], *ENTRY)
        if repack != archive.read_bytes():
            raise ValueError(f"The {kind} reference ZIP was not reproduced.")

    def best(stage: str, kind: str) -> tuple[int, str]:
        return min(
            (sizes[kind], codec) for codec, sizes in stages[stage]["zip_bytes_by_codec"].items()
        )

    def replay(stage: str) -> tuple[str, dict]:
        files = structural_sources(stage)
        selected = {}
        verified_codecs = set()
        for kind, payload in payloads.items():
            size, codec = best(stage, kind)
            coded = encode(files, codec, kind)
            if codec not in verified_codecs:
                if predict(package(coded, *ENTRY), examples) != base:
                    raise ValueError(f"The bundled {stage} grammar changed prerepair decisions.")
                verified_codecs.add(codec)
            archive = package(coded | payload, *ENTRY)
            if predict(archive, examples) != exact:
                raise ValueError(f"The packaged {stage} {kind} failed the replay.")
            path = output / f"{stage}_{kind}.zip"
            path.write_bytes(archive)
            selected[kind] = {
                "codec": codec,
                "zip_bytes": size,
                "mdl_bytes": round(size + residual, 6),
                "delta_from_exp23_bytes": size - references[kind].stat().st_size,
                "archive_sha256": sha256(archive).hexdigest(),
            }
        return stage, selected

    eligible = [stage for stage in stages if stages[stage]["zip_bytes_by_codec"]]
    with ThreadPoolExecutor(max_workers=3) as pool:
        verified = dict(pool.map(replay, eligible))

    for stage, scores in verified.items():
        stages[stage]["best"] = scores
    selected = {
        kind: min(eligible, key=lambda stage: (best(stage, kind)[0], stage != "baseline"))
        for kind in REPAIRS
    }
    result = {
        "observations_sha256": corpus.digest,
        "corpus": corpus.size,
        "replayed_texts_per_archive": len(examples),
        "repairs": dict(repairs),
        "mixed_texts": len(residuals),
        "mixed_residual_bytes": round(residual, 6),
        "exp23_reference_zip_bytes": {
            kind: path.stat().st_size for kind, path in references.items()
        },
        "stages": stages,
        "selected": selected,
    }
    (output / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    return result
