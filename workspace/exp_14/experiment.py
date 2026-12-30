import argparse
import json
import lzma
import subprocess
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from random import Random
from tarfile import open as open_tar
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, pack_theory, predict
from workspace.compare_mdl import ROOT, corpus

from .compression import encode_groups, english_groups, member_bytes, reduce_japanese
from .storage import (
    ADVERB_DERIVATION,
    HEADER,
    PAST_ADJECTIVE,
    PROGRESSIVE_ADJECTIVE,
    read_english,
    read_groups,
)

HERE = Path(__file__).resolve().parent
REFERENCE = "b6677cc"
BASE_RUNTIME = ("__init__.py", "grammar.py", "english.py", "japanese.py")
FILES = (*BASE_RUNTIME, "storage.py", "en.bin", "ja.bin", "flips.bin")


def archive_theory(source: Path, module: str, files: tuple[str, ...]) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-exp14-pack-") as directory:
        root = Path(directory)
        (root / module).mkdir()
        for name in files:
            (root / module / name).write_bytes((source / name).read_bytes())
        return pack_theory(
            root,
            [f"{module}/{name}" for name in files],
            {"text": (f"{module}.grammar", "Grammar")},
        )


def reference(root: Path) -> tuple[dict, dict, list[str], bytes, dict]:
    data = subprocess.check_output(["git", "archive", REFERENCE, "workspace/exp_13"], cwd=ROOT)
    with open_tar(fileobj=BytesIO(data)) as source:
        source.extractall(root, filter="data")
    directory = root / "workspace" / "exp_13"
    parts = (*BASE_RUNTIME, "en.xz", "ja.xz", "flips.json")
    archive = archive_theory(directory, "exp13", parts)
    result = read_json(directory / "results.json")
    if sha256(archive).hexdigest() != result["model"]["theory_zip_sha256"]:
        raise ValueError("The archived exp13 differs from its frozen result.")
    en = json.loads(lzma.decompress((directory / "en.xz").read_bytes()))
    ja = json.loads(lzma.decompress((directory / "ja.xz").read_bytes()))
    return en, ja, read_json(directory / "flips.json"), archive, result


def fit_english(lexicon: dict[str, list[str]]) -> tuple[bytes, dict]:
    specs = [
        (families, layout, "none", 0) for families in range(16) for layout in ("groups", "tags")
    ]
    specs.extend((families, "ordered", "none", 0) for families in (0, 7, 11, 13, 15))
    specs.extend(
        (families, layout, blocking, 0)
        for families in (7, 11, 13, 15)
        for layout in ("groups", "ordered")
        for blocking in ("missing", "partial")
    )

    def encode(spec: tuple[int, str, str, int], *, thorough: bool) -> bytes:
        families, layout, blocking, derivations = spec
        groups, metadata, word_ids = english_groups(
            lexicon, families, layout=layout, blocking=blocking, derivations=derivations
        )
        return encode_groups(groups, metadata, thorough=thorough, word_ids=word_ids)

    coarse = {spec: member_bytes(encode(spec, thorough=False)) for spec in specs}
    ranked = sorted(coarse, key=lambda spec: (coarse[spec], spec))
    adjective_derivations = PAST_ADJECTIVE | PROGRESSIVE_ADJECTIVE
    for families, layout, blocking, _ in ranked[:3]:
        for mode in (
            ADVERB_DERIVATION,
            adjective_derivations,
            ADVERB_DERIVATION | adjective_derivations,
        ):
            spec = families, layout, blocking, mode
            coarse[spec] = member_bytes(encode(spec, thorough=False))
    ranked = sorted(coarse, key=lambda spec: (coarse[spec], spec))
    shortlist = set(ranked[:4])
    shortlist.add((15, "ordered", "missing", 0))
    shortlist.update(
        next(spec for spec in ranked if spec[2] == mode) for mode in ("none", "missing", "partial")
    )
    shortlist.update(spec for spec in specs if spec[0] == 0)
    refined = {}
    for spec in sorted(shortlist):
        refined[spec] = encode(spec, thorough=True)
    choice = min(refined, key=lambda spec: member_bytes(refined[spec]))
    return refined[choice], {
        "family_mask": choice[0],
        "layout": choice[1],
        "root_blocks": choice[2],
        "derivation_mask": choice[3],
        "candidates_after_refinement": [
            {
                "family_mask": families,
                "layout": layout,
                "root_blocks": blocking,
                "derivation_mask": derivations,
                "bytes": member_bytes(data),
            }
            for (families, layout, blocking, derivations), data in refined.items()
        ],
        "no_morphology_compressed_bytes": min(
            member_bytes(data) for (families, _, _, _), data in refined.items() if not families
        ),
    }


def metadata(path: Path) -> dict:
    data = path.read_bytes()
    (size,) = HEADER.unpack_from(data)
    return json.loads(data[HEADER.size : HEADER.size + size])


def verify(
    archive: bytes, base: bytes, full_english: dict, reduced_japanese: dict, flips: list[str]
) -> tuple[int, int]:
    if read_english(HERE / "en.bin") != full_english:
        raise ValueError("English lexical categories changed.")
    (na, i), _ = read_groups(HERE / "ja.bin")
    if {"na": sorted(na), "i": sorted(i)} != reduced_japanese:
        raise ValueError("Japanese lexical data failed to round-trip.")
    (stored_flips,), _ = read_groups(HERE / "flips.bin")
    if sorted(stored_flips) != sorted(flips):
        raise ValueError("Literal repairs changed.")

    old, _, _ = corpus(ROOT, read_judgments=False, through=9)
    texts = sorted({text for _, text in old})
    gate = read_json(ROOT / "workspace" / "benchmarks" / "diagnostic_gate" / "test.json")
    gate_texts = [item["sentence"] for item in gate["items"]]
    expected_gate = [item["label"] for item in gate["items"]]
    queries: list[Example] = [("text", text) for text in texts + gate_texts]
    shuffled = queries.copy()
    Random(91704).shuffle(shuffled)
    previous = dict(zip(shuffled, predict(base, shuffled), strict=True))
    current = dict(zip(shuffled, predict(archive, shuffled), strict=True))
    if previous != current or [current["text", text] for text in gate_texts] != expected_gate:
        raise ValueError("The compressed theory differs from the reference predictions.")
    return len(texts), len(gate_texts)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compress exp13's dictionaries reversibly.")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="llm-linguistics-exp14-source-") as directory:
        en, ja, flips, base, previous = reference(Path(directory))
    reduced = reduce_japanese(ja)
    report_path = HERE / "results.json"
    if args.fit:
        en_data, search = fit_english(en)
        (HERE / "en.bin").write_bytes(en_data)
        full_ja = encode_groups([ja["na"], ja["i"]], {}, thorough=True)
        reduced_ja = encode_groups([reduced["na"], reduced["i"]], {}, thorough=True)
        (HERE / "ja.bin").write_bytes(reduced_ja)
        (HERE / "flips.bin").write_bytes(encode_groups([flips], {}, thorough=True))
        search["japanese_before_suffix_reduction_bytes"] = member_bytes(full_ja)
    else:
        search = read_json(report_path)["search"]

    archive = archive_theory(HERE, "exp14", FILES)
    texts, gate = verify(archive, base, en, reduced, flips)
    with ZipFile(BytesIO(archive)) as source:
        components = {name: source.getinfo(f"exp14/{name}").compress_size for name in FILES[-3:]}
    metadata_by_file = {name: metadata(HERE / name) for name in FILES[-3:]}
    bits = previous["model"]["mixed_residual_bits"]
    result = {
        "reference_revision": REFERENCE,
        "reference": previous["model"],
        "corpus": previous["corpus"],
        "english_entries": len(en),
        "japanese_entries": {
            "original": sum(map(len, ja.values())),
            "reduced": sum(map(len, reduced.values())),
        },
        "verified_observed_texts": texts,
        "verified_regression_gate_texts": gate,
        "compression": {
            name: {
                "format": info["format"],
                "lzma": info["lzma"],
                "compressed_bytes": components[name],
            }
            for name, info in metadata_by_file.items()
        },
        "search": search,
        "model": {
            "theory_zip_bytes": len(archive),
            "mixed_residual_bits": bits,
            "total_bytes_equivalent": round(len(archive) + bits / 8, 6),
            "theory_zip_sha256": sha256(archive).hexdigest(),
        },
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.fit:
        report_path.write_text(rendered, encoding="utf-8")
    elif result != read_json(report_path):
        raise ValueError("The stored result differs from the verified archive.")
    if args.bundle is not None:
        args.bundle.write_bytes(archive)
    print(rendered, end="")


if __name__ == "__main__":
    main()
