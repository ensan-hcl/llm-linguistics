import bz2
from collections import Counter
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from hashlib import sha256
from io import BytesIO
from math import fsum, log2
from zipfile import ZipFile

from llm_linguistics.mdl import Example, predict

from .archive import MODEL, ROOT, package
from .hypotheses import OPTIONS, compile_model
from .observations import LANGUAGES, Counts
from .repairs import dictionary_repairs, fingerprint_repairs
from .source_bundle import bundled_sources

ENTRY = ("separate", "Separate")
CODEC = "bz2_stream"
REFERENCE = ROOT / "reference" / "baseline_exact.zip"
REFERENCE_FILTER = ROOT / "reference" / "baseline_fingerprint.zip"


@cache
def fingerprint_runtime() -> dict[str, bytes]:
    with ZipFile(REFERENCE_FILTER) as archive:
        source = archive.read("theory/sources.bin")
    strings = bz2.decompress(source).decode().split("\0")
    modules = dict(zip(strings[::2], strings[1::2], strict=True))
    return {
        "repairs.py": modules["repairs"].encode(),
        **{name: (MODEL / name).read_bytes() for name in ("filter_repair.py", "fingerprints.py")},
    }


def encode(files: dict[str, bytes], encoding: str) -> dict[str, bytes]:
    if encoding == "exact":
        return bundled_sources(files, CODEC)
    runtime = fingerprint_runtime()
    coded = bundled_sources(files | {"repairs.py": runtime["repairs.py"]}, CODEC)
    return coded | {name: data for name, data in runtime.items() if name != "repairs.py"}


def size_report(archive: bytes, votes: Counts, decisions: Mapping[Example, bool]) -> dict:
    errors = set()
    by_language = {lang: {"unanimous": 0, "overaccept": 0, "underaccept": 0} for lang in LANGUAGES}
    residual = []
    for (lang, text), counts in votes.items():
        decision = decisions[lang, text]
        if len(counts) == 2:
            residual.append(-log2(counts[decision] / counts.total()))
        else:
            stats = by_language[lang]
            stats["unanimous"] += 1
            if not counts[decision]:
                errors.add((lang, text))
                stats["overaccept" if decision else "underaccept"] += 1
    for stats in by_language.values():
        stats["repairs"] = stats["overaccept"] + stats["underaccept"]
        stats["correct"] = stats["unanimous"] - stats["repairs"]
    residual_bytes = fsum(residual) / 8
    return {
        "texts": len(votes),
        "judgments": sum(n.total() for n in votes.values()),
        "zip_bytes": len(archive),
        "mdl_bytes": round(len(archive) + residual_bytes, 6),
        "mixed_residual_bytes": round(residual_bytes, 6),
        "repairs": len(errors),
        "by_language": by_language,
        "sha256": sha256(archive).hexdigest(),
    }


def errors(counts: Counts, decisions: Mapping[Example, bool]) -> frozenset[Example]:
    return frozenset(
        key for key, votes in counts.items() if len(votes) == 1 and not votes[decisions[key]]
    )


def moves(
    counts: Counts, before: Mapping[Example, bool], after: Mapping[Example, bool]
) -> dict[str, dict[str, int]]:
    previous, current = errors(counts, before), errors(counts, after)
    fixed, new = (
        Counter(key[0] for key in previous - current),
        Counter(key[0] for key in current - previous),
    )
    return {
        lang: {
            "fixed": fixed[lang],
            "introduced": new[lang],
            "changed": sum(key[0] == lang and before[key] != after[key] for key in counts),
        }
        for lang in LANGUAGES
    }


@cache
def exact_payload(keys: frozenset[Example]) -> bytes:
    return dictionary_repairs(keys)[0]


def archived_repair(architecture: bytes) -> bytes:
    with ZipFile(BytesIO(architecture)) as archive:
        return archive.read("theory/repairs.bin")


class Fit:
    def __init__(self, reference: Counts) -> None:
        self.reference = reference
        self.cache: dict[bytes, dict[Example, bool]] = {}
        self.frozen_payload = archived_repair(REFERENCE.read_bytes())

    def predictions(self, files: dict[str, bytes], examples: Counts) -> dict[Example, bool]:
        archive = package(encode(files, "exact"), *ENTRY)
        key = sha256(archive).digest()
        cached = self.cache.setdefault(key, {})
        missing = [example for example in examples if example not in cached]
        cached.update(zip(missing, predict(archive, missing) if missing else (), strict=True))
        return cached

    def measure(
        self,
        files: dict[str, bytes],
        counts: Counts,
        decisions: Mapping[Example, bool],
        encoding: str,
        baseline_keys: frozenset[Example],
    ) -> tuple[bytes, dict]:
        keys = errors(counts, decisions)
        if encoding == "exact":
            payload = {
                "repairs.bin": self.frozen_payload if keys == baseline_keys else exact_payload(keys)
            }
        else:
            payload = fingerprint_repairs(counts.keys(), keys)
        archive = package(encode(files, encoding) | payload, *ENTRY)
        return archive, size_report(archive, counts, decisions)

    def compare(
        self,
        counts: Counts,
        prior: tuple[str, ...],
        focus: str,
        round_number: int,
        visits: int,
    ) -> tuple[tuple[str, ...], dict[str, bytes], dict]:
        options = OPTIONS[focus]
        index = (2 * visits) % len(options)
        offered = (options[index], options[(index + 1) % len(options)])
        before = set(prior)
        revisions = [tuple(sorted(before ^ {option})) for option in offered] + [
            tuple(sorted(before ^ set(offered)))
        ]
        for frame in ("selection_frame", "placement_frame"):
            if set(offered) == {frame, f"{frame}_productive"}:
                revisions[-1] = tuple(sorted(before ^ {f"{frame}_compiled"}))
        profiles = list(dict.fromkeys([(), prior, *revisions]))
        files = {candidate: compile_model(candidate) for candidate in profiles}
        reference = self.predictions(files[()], counts)
        baseline_keys = errors(self.reference, reference)

        def evaluate(name: tuple[str, ...]) -> tuple[tuple[str, ...], dict]:
            decisions = self.predictions(files[name], counts)
            archive, current = self.measure(files[name], counts, decisions, "exact", baseline_keys)
            fixed_archive, fixed = self.measure(
                files[name],
                self.reference,
                decisions,
                "exact",
                baseline_keys,
            )
            return name, {
                "archive": archive,
                "cumulative": current,
                "fixed": fixed,
                "fixed_archive": fixed_archive,
                "fixed_vs_reference": moves(self.reference, reference, decisions),
                "cumulative_vs_reference": moves(counts, reference, decisions),
            }

        with ThreadPoolExecutor(max_workers=4) as workers:
            candidates = dict(workers.map(evaluate, profiles))
        best = min(
            profiles,
            key=lambda name: (
                candidates[name]["cumulative"]["mdl_bytes"],
                candidates[name]["fixed"]["mdl_bytes"],
                name != prior,
                name,
            ),
        )
        archives = {
            "after": candidates[best]["archive"],
            "fixed": candidates[best]["fixed_archive"],
        }
        baselines = (
            profiles if any(feature.endswith("_frame") for feature in offered) else [(), best]
        )
        fingerprints = []
        for name in dict.fromkeys(baselines):
            decisions = self.predictions(files[name], counts)
            totals = {}
            for label, votes in (("fixed", self.reference), ("cumulative", counts)):
                archive, totals[label] = self.measure(
                    files[name],
                    votes,
                    decisions,
                    "fingerprint",
                    baseline_keys,
                )
                if name == best:
                    archives[f"{label}_fingerprint"] = archive
            fingerprints.append({"features": list(name), **totals})
        reports = []
        for name, candidate in candidates.items():
            reports.append(
                {
                    "features": list(name),
                    **{key: val for key, val in candidate.items() if not key.endswith("archive")},
                }
            )
        return (
            best,
            archives,
            {
                "round": round_number,
                "focus": focus,
                "offered": list(offered),
                "prior": list(prior),
                "adopted": list(best),
                "candidates": reports,
                "fingerprints": fingerprints,
            },
        )


def verify(archive: bytes, counts: Counts) -> None:
    keys = list(counts)
    for key, output in zip(keys, predict(archive, keys), strict=True):
        if not counts[key][output]:
            raise ValueError(f"Archive failed the repaired observation replay at {key!r}.")


def reference_details(corpus: Counts, fit: Fit) -> dict:
    files = compile_model(())
    raw = fit.predictions(files, corpus)
    exact = REFERENCE.read_bytes()
    filtered = REFERENCE_FILTER.read_bytes()
    return {
        "exact": size_report(exact, corpus, raw),
        "fingerprint": size_report(filtered, corpus, raw),
        "source_codec": CODEC,
        "repair_encodings": ["dictionary", "guarded_xor_filter"],
    }


def assert_reference_sources() -> None:
    files = compile_model(())
    for encoding, path, members in (
        ("exact", REFERENCE, ("repairs.bin",)),
        ("fingerprint", REFERENCE_FILTER, ("filter.bin", "vetoes.json")),
    ):
        with ZipFile(path) as reference:
            payload = {name: reference.read(f"theory/{name}") for name in members}
        if package(encode(files, encoding) | payload, *ENTRY) != path.read_bytes():
            raise ValueError(f"The {encoding} source representation does not match the reference.")
