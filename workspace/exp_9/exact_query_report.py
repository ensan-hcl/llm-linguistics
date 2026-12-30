import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from math import fsum, log2
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from llm_linguistics.mdl import ENTRYPOINTS_FILE, Example, pack_theory
from workspace.compare_mdl import ROOT, corpus

from .exact_query import JAPANESE_SCRIPT
from .report import EXP9, HERE, json_bytes
from .vocabulary_report import predict_bundles


def bundle(flips: list[str], *, default: int | None, grammar: bytes | None = None) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-repaired-theory-") as directory:
        root = Path(directory)
        files = ["query.py", "rules.json"]
        entrypoints = {}
        if grammar is not None:
            with ZipFile(BytesIO(grammar)) as archive:
                archive.extractall(root)
                files.extend(name for name in archive.namelist() if name != ENTRYPOINTS_FILE)
            entrypoints = EXP9.entrypoints
        (root / "query.py").write_bytes((HERE / "exact_query.py").read_bytes())
        (root / "rules.json").write_bytes(json_bytes({"default": default, "flips": flips}))
        return pack_theory(root, files, entrypoints)


def query_archive(archive: bytes, texts: list[str]) -> dict[str, int]:
    shuffled = texts.copy()
    Random(90725).shuffle(shuffled)
    worker = (
        "import json, sys; sys.path[:0] = sys.argv[1:]; "
        "from query import Query; query = Query(); "
        "json.dump({text: query(text) for text in json.load(sys.stdin)}, sys.stdout)"
    )
    with TemporaryDirectory(prefix="llm-linguistics-repaired-check-") as directory:
        with ZipFile(BytesIO(archive)) as source:
            source.extractall(directory)

        def run(shard: list[str]) -> dict[str, int]:
            process = subprocess.run(
                [sys.executable, "-I", "-S", "-B", "-c", worker, str(ROOT / "src"), directory],
                cwd=directory,
                input=json.dumps(shard, ensure_ascii=False),
                encoding="utf-8",
                stdout=subprocess.PIPE,
                check=True,
            )
            return json.loads(process.stdout)

        with ThreadPoolExecutor(max_workers=4) as pool:
            return {
                text: value
                for part in pool.map(run, [shuffled[i::4] for i in range(4)])
                for text, value in part.items()
            }


def report(*, output: Path | None) -> dict:
    examples, observed, summary = corpus(ROOT, read_judgments=True, through=9)
    counts: dict[str, Counter[bool]] = defaultdict(Counter)
    for (language, text), answer in zip(examples, observed, strict=True):
        inferred_language = "ja" if JAPANESE_SCRIPT.search(text) else "en"
        if language != inferred_language:
            raise ValueError(f"Could not infer the language of {text!r} from the text alone.")
        counts[text][answer] += 1
    texts = sorted(counts)
    binary = {text: int(next(iter(counts[text]))) for text in texts if len(counts[text]) == 1}
    mixed = [text for text in texts if len(counts[text]) == 2]
    queries: list[Example] = [
        ("ja" if JAPANESE_SCRIPT.search(text) else "en", text) for text in texts
    ]
    grammar = EXP9.bundle(ROOT)
    exp9 = predict_bundles({"exp9": grammar}, queries)["exp9"]
    theories = (
        ("constant_0", 0, [0] * len(texts), None),
        ("constant_1", 1, [1] * len(texts), None),
        ("exp9", None, exp9, grammar),
    )
    models = {}
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)

    for name, default, predictions, base in theories:
        flips = [
            text
            for text, prediction in zip(texts, predictions, strict=True)
            if text in binary and prediction != binary[text]
        ]
        archive = bundle(flips, default=default, grammar=base)
        verified = query_archive(archive, texts)
        if set(verified) != set(texts) or any(value not in (0, 1) for value in verified.values()):
            raise ValueError("The repaired theory must give a binary answer for every query.")
        if any(verified[text] != target for text, target in binary.items()):
            raise ValueError("The repaired theory must match every unambiguous judgment.")
        residual_bits = fsum(
            -log2(counts[text][bool(verified[text])] / counts[text].total()) for text in mixed
        )
        with ZipFile(BytesIO(archive)) as source:
            rule_bytes = source.getinfo("rules.json").compress_size
        models[name] = {
            "repaired_texts": len(flips),
            "rule_bytes_in_zip": rule_bytes,
            "theory_zip_bytes": len(archive),
            "mixed_residual_bits": round(residual_bits, 6),
            "total_bits": round(8 * len(archive) + residual_bits, 6),
            "total_bytes_equivalent": round(len(archive) + residual_bits / 8, 6),
            "theory_zip_sha256": sha256(archive).hexdigest(),
        }
        if output is not None:
            (output / f"{name}.zip").write_bytes(archive)
    return {
        "corpus": {**summary, "judgments_sha256": sha256(bytes(observed)).hexdigest()},
        "binary_texts": len(binary),
        "binary_judgments": sum(counts[text].total() for text in binary),
        "mixed_texts": len(mixed),
        "mixed_judgments": sum(counts[text].total() for text in mixed),
        "mixed_residual_code": "-log2(1 - abs(prediction - p)), once per mixed text",
        "base_exp9_zip_sha256": sha256(grammar).hexdigest(),
        "models": models,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Score repaired binary theories with mixed residuals."
    )
    parser.add_argument("--bundles", type=Path)
    args = parser.parse_args()
    print(json.dumps(report(output=args.bundles), ensure_ascii=False, indent=2))
