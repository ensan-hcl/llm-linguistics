import argparse
import bz2
import json
import lzma
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
from math import fsum, log2
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, pack_theory, predict
from workspace.compare_mdl import ROOT, corpus

from .indexed import HEADER, mask
from .literal import ENCODINGS, lzma_filter, unpack

HERE = Path(__file__).resolve().parent


def bundle(runtime: str, data: bytes) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-exp11-") as directory:
        root = Path(directory)
        (root / "grammar.py").write_bytes((HERE / f"{runtime}.py").read_bytes())
        (root / "rules.bin").write_bytes(data)
        return pack_theory(root, ("grammar.py", "rules.bin"), {"text": ("grammar", "Grammar")})


def records(exceptions: set[str], *, reverse: bool, front_code: bool) -> str:
    entries = sorted(text[::-1] if reverse else text for text in exceptions)
    if front_code:
        previous = ""
        for i, text in enumerate(entries):
            prefix = 0
            for left, right in zip(previous, text, strict=False):
                if left != right:
                    break
                prefix += 1
            entries[i] = chr(prefix + 1) + text[prefix:]
            previous = text
    return "\0".join(entries)


def literal_rules(exceptions: set[str]) -> tuple[dict, bytes]:
    if any("\0" in text for text in exceptions):
        raise ValueError("The literal format requires exception keys to exclude NUL.")
    best_size = float("inf")
    best_parameters = {}
    best_data = b""

    def consider(parameters: dict, data: bytes) -> None:
        nonlocal best_size, best_parameters, best_data
        size = len(bundle("literal", data))
        if size < best_size:
            best_size, best_parameters, best_data = size, parameters, data

    for reverse, front_code in product((False, True), repeat=2):
        text = records(exceptions, reverse=reverse, front_code=front_code)
        for index, encoding in enumerate(ENCODINGS):
            flags = index | (4 if reverse else 0) | (8 if front_code else 0)
            source = text.encode(encoding)
            settings = {"encoding": encoding, "reversed": reverse, "front_coded": front_code}
            consider({**settings, "compression": "zip"}, bytes((flags, 0)) + source)
            consider(
                {**settings, "compression": "bzip2"},
                bytes((flags, 1)) + bz2.compress(source),
            )
            for lc, lp, pb in product((0, 1, 2, 3, 4), (0, 1), (0, 1, 2)):
                if lc + lp > 4:
                    continue
                options = {**lzma_filter(lc, lp, pb), "mode": lzma.MODE_NORMAL, "nice_len": 273}
                encoded = lzma.compress(source, format=lzma.FORMAT_RAW, filters=[options])
                consider(
                    {**settings, "compression": "lzma", "lc": lc, "lp": lp, "pb": pb},
                    bytes((flags, 2, lc, lp, pb)) + encoded,
                )
    if unpack(best_data) != exceptions:
        raise ValueError("Literal compression changed the repair rules.")
    return best_parameters, best_data


def solve(rows: list[int], width: int) -> int | None:
    """Solve the XOR constraints. The lowest bit of each row is its target."""
    basis = [0] * (width + 1)
    for row in rows:
        while row > 1:
            pivot = row.bit_length() - 1
            if basis[pivot]:
                row ^= basis[pivot]
            else:
                basis[pivot] = row
                break
        if row == 1:
            return None

    solution = 0
    for pivot in range(1, width + 1):
        row = basis[pivot]
        if row and ((row & 1) ^ ((row >> 1) & solution).bit_count() % 2):
            solution |= 1 << (pivot - 1)
    return solution


def indexed_rules(targets: dict[str, int]) -> tuple[dict, bytes]:
    best: tuple[int, dict, bytes] | None = None
    for slack in (8, 24, 64):
        width = len(targets) + slack
        for degree in (9, 13):
            for seed in range(3):
                rows = [
                    (mask(text, width, degree, seed) << 1) | flip for text, flip in targets.items()
                ]
                solution = solve(rows, width)
                if solution is None:
                    continue
                table = solution.to_bytes((solution.bit_length() + 7) // 8, "little")
                data = HEADER.pack(width, degree, seed) + table
                size = len(bundle("indexed", data))
                if best is None or size < best[0]:
                    best = size, {"width": width, "degree": degree, "seed": seed}, data
    if best is None:
        raise ValueError("Could not construct an exact text-indexed repair table.")
    return best[1], best[2]


def evaluate(archive: bytes, counts: dict[str, Counter[bool]], exceptions: set[str]) -> dict:
    queries: list[Example] = [("text", text) for text in counts]
    Random(90729).shuffle(queries)
    outputs = predict(archive, queries)
    residuals = []
    for (_, text), value in zip(queries, outputs, strict=True):
        if type(value) is not bool or value != (text not in exceptions):
            raise ValueError(f"The archived theory changed the answer for {text!r}.")
        judgments = counts[text]
        if len(judgments) == 2:
            residuals.append(-log2(judgments[value] / judgments.total()))
    bits = fsum(residuals)
    with ZipFile(BytesIO(archive)) as source:
        payload = source.getinfo("rules.bin")
    return {
        "theory_zip_bytes": len(archive),
        "rules_bytes": payload.file_size,
        "rules_compressed_bytes": payload.compress_size,
        "mixed_residual_bits": round(bits, 6),
        "total_bits": round(8 * len(archive) + bits, 6),
        "total_bytes_equivalent": round(len(archive) + bits / 8, 6),
        "theory_zip_sha256": sha256(archive).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compress the constant-1 repair rules.")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--bundles", type=Path)
    args = parser.parse_args()
    examples, observed, summary = corpus(ROOT, read_judgments=True, through=9)
    summary["judgments_sha256"] = sha256(bytes(observed)).hexdigest()
    previous = read_json(HERE.parent / "exp_10" / "results.json")
    if summary != previous["corpus"]:
        raise ValueError("The observation corpus differs from exp10.")
    counts: dict[str, Counter[bool]] = defaultdict(Counter)
    for (_, text), judgment in zip(examples, observed, strict=True):
        counts[text][judgment] += 1
    exceptions = {text for text, values in counts.items() if set(values) == {False}}
    fitters = {
        "literal": lambda: literal_rules(exceptions),
        "indexed": lambda: indexed_rules(
            {text: int(text in exceptions) for text in sorted(counts)}
        ),
    }
    results = {}
    if args.bundles is not None:
        args.bundles.mkdir(parents=True, exist_ok=True)
    for name, fit in fitters.items():
        path = HERE / f"{name}_rules.bin"
        if args.fit:
            parameters, data = fit()
            path.write_bytes(data)
        else:
            parameters = read_json(HERE / "results.json")["models"][name]["encoding"]
            data = path.read_bytes()
        archive = bundle(name, data)
        results[name] = {"encoding": parameters, **evaluate(archive, counts, exceptions)}
        if args.bundles is not None:
            (args.bundles / f"{name}.zip").write_bytes(archive)
    result = {
        "corpus": summary,
        "text_keys": len(counts),
        "unanimous_texts": sum(len(values) == 1 for values in counts.values()),
        "exception_texts": len(exceptions),
        "mixed_texts": sum(len(values) == 2 for values in counts.values()),
        "repaired_constant_1": previous["baselines"]["constant_1"],
        "exp10": previous["candidates"][previous["selected"]],
        "models": results,
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    path = HERE / "results.json"
    if args.fit:
        path.write_text(rendered, encoding="utf-8")
    elif result != read_json(path):
        raise ValueError("The persisted theories differ from their verified scores.")
    print(rendered, end="")


if __name__ == "__main__":
    main()
