import argparse
import json
from collections import Counter, defaultdict, deque
from hashlib import sha256
from math import exp, fsum, log2, sqrt
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, pack_theory, predict
from workspace.compare_mdl import ROOT, corpus

from .grammar import FILTER_HEADER, features, fingerprint_hit, language, locations, table_value

HERE = Path(__file__).resolve().parent
SEED = 90731


def json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def train(rows: list[tuple[set[int], float]], width: int, seed: int) -> bytes:
    rng = Random(seed)
    order = list(range(len(rows)))
    weights = [0.0] * width
    totals = [0.0] * width
    scale = [1 / sqrt(max(1, len(keys))) for keys, _ in rows]
    for epoch in range(18):
        rng.shuffle(order)
        rate = 0.45 / (1 + epoch / 5)
        for i in order:
            keys, target = rows[i]
            margin = sum(weights[key] for key in keys) * scale[i]
            error = target - 1 / (1 + exp(-max(-30, min(30, margin))))
            update = rate * scale[i] * error
            for key in keys:
                weights[key] += update
        for i, value in enumerate(weights):
            weights[i] = value * 0.99
            if epoch >= 12:
                totals[i] += value
    maximum = max(abs(value) for value in totals)
    factor = 110 / maximum if maximum else 1
    return bytes(128 + round(value * factor) for value in totals)


def filter_table(repairs: list[str], bits: int, seed: int) -> tuple[int, bytes] | None:
    block_size = (13 * len(repairs) + 29) // 30
    size = 3 * block_size
    edges = [locations(text, block_size, bits, seed) for text in repairs]
    degree = [0] * size
    edges_at = [0] * size
    for index, (a, b, c, _) in enumerate(edges):
        for position in (a, b, c):
            degree[position] += 1
            edges_at[position] ^= index
    queue = deque(i for i, count in enumerate(degree) if count == 1)
    order = []
    while queue:
        position = queue.popleft()
        if degree[position] != 1:
            continue
        index = edges_at[position]
        order.append((position, index))
        for member in edges[index][:3]:
            degree[member] -= 1
            edges_at[member] ^= index
            if degree[member] == 1:
                queue.append(member)
    if len(order) != len(edges):
        return None

    table = bytearray((size * bits + 7) // 8)
    for position, index in reversed(order):
        a, b, c, tag = edges[index]
        value = (
            tag
            ^ table_value(table, a, bits)
            ^ table_value(table, b, bits)
            ^ table_value(table, c, bits)
        )
        offset, shift = divmod(position * bits, 8)
        table[offset] ^= (value << shift) & 255
        if shift + bits > 8:
            table[offset + 1] ^= value >> (8 - shift)
    return block_size, bytes(table)


def bundle(weights: bytes, filter_data: bytes, vetoes: bytes) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-exp12-") as directory:
        path = Path(directory)
        (path / "grammar.py").write_bytes((HERE / "grammar.py").read_bytes())
        (path / "weights.bin").write_bytes(weights)
        (path / "filter.bin").write_bytes(filter_data)
        (path / "vetoes.json").write_bytes(vetoes)
        return pack_theory(
            path,
            ("grammar.py", "weights.bin", "filter.bin", "vetoes.json"),
            {"text": ("grammar", "Grammar")},
        )


def fit(counts: dict[str, Counter[bool]]) -> tuple[bytes, bytes, bytes, dict]:
    texts = sorted(counts)
    labels = {text: counts[text][True] / counts[text].total() for text in texts}
    widths = (512, 1024, 2048)
    choices = []
    for width in widths:
        keys = {text: features(text, language(text), width) for text in texts}
        groups = [[text for text in texts if language(text) == lang] for lang in (0, 1)]
        # Select capacity using only a split of the previously collected observations.
        locked = set(Random(SEED).sample(texts, len(texts) // 5))
        weights = [
            train([(keys[text], labels[text]) for text in group if text not in locked], width, SEED)
            for group in groups
        ]
        correct = sum(
            (sum(weights[language(text)][i] - 128 for i in keys[text]) >= 0)
            == int(labels[text] >= 0.5)
            for text in locked
        )
        choices.append((correct, width, keys, groups))
    _, width, keys, groups = max(choices, key=lambda entry: (entry[0], -entry[1]))
    weights = [
        train([(keys[text], labels[text]) for text in group], width, SEED) for group in groups
    ]
    hard = {text: bool(labels[text]) for text in texts if len(counts[text]) == 1}
    repairs = [
        text
        for text, expected in hard.items()
        if (sum(weights[language(text)][i] - 128 for i in keys[text]) >= 0) != expected
    ]
    repair_set = set(repairs)
    best = None
    for bits in (6, 8, 10, 12):
        for seed in range(16):
            table = filter_table(repairs, bits, seed)
            if table is None:
                continue
            block_size, data = table
            vetoes = [
                text
                for text in texts
                if text not in repair_set and fingerprint_hit(data, text, block_size, bits, seed)
            ]
            header = FILTER_HEADER.pack(block_size, bits, seed)
            size = len(bundle(b"".join(weights), header + data, json_bytes(vetoes)))
            if best is None or size < best[0]:
                best = size, header + data, json_bytes(vetoes), bits, seed, len(vetoes)
    if best is None:
        raise ValueError("Could not build the fingerprint table.")
    _, table, vetoes_data, bits, seed, veto_count = best
    details = {
        "width_per_language": width,
        "base_validation": [
            {"width_per_language": w, "correct": correct} for correct, w, _, _ in choices
        ],
        "base_validation_texts": len(texts) // 5,
        "repair_texts": len(repairs),
        "fingerprint_bits": bits,
        "hash_seed": seed,
        "veto_texts": veto_count,
    }
    return b"".join(weights), table, vetoes_data, details


def score(archive: bytes, counts: dict[str, Counter[bool]]) -> dict:
    examples: list[Example] = [("text", text) for text in sorted(counts)]
    Random(SEED).shuffle(examples)
    answers = predict(archive, examples)
    residuals = []
    for (_, text), answer in zip(examples, answers, strict=True):
        observed = counts[text]
        if type(answer) is not bool or not observed[answer]:
            raise ValueError(f"The repaired theory misses the observed label for {text!r}.")
        if len(observed) == 2:
            residuals.append(-log2(observed[answer] / observed.total()))
    bits = fsum(residuals)
    return {
        "theory_zip_bytes": len(archive),
        "mixed_residual_bits": round(bits, 6),
        "total_bytes_equivalent": round(len(archive) + bits / 8, 6),
        "theory_zip_sha256": sha256(archive).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit or verify the guarded repair theory.")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    examples, observed, summary = corpus(ROOT, read_judgments=True, through=9)
    summary["judgments_sha256"] = sha256(bytes(observed)).hexdigest()
    baseline = read_json(HERE.parent / "exp_11" / "results.json")
    if summary != baseline["corpus"]:
        raise ValueError("The observation corpus differs from exp11.")
    counts: dict[str, Counter[bool]] = defaultdict(Counter)
    for (_, text), answer in zip(examples, observed, strict=True):
        counts[text][answer] += 1
    paths = [HERE / name for name in ("weights.bin", "filter.bin", "vetoes.json")]
    result_path = HERE / "results.json"
    if args.fit:
        weights, table, vetoes, details = fit(counts)
        for path, data in zip(paths, (weights, table, vetoes), strict=True):
            path.write_bytes(data)
    else:
        weights, table, vetoes = [path.read_bytes() for path in paths]
        details = read_json(result_path)["fit"]
    archive = bundle(weights, table, vetoes)
    result = {
        "corpus": summary,
        "fit": details,
        "model": score(archive, counts),
        "exp10": baseline["exp10"],
        "exp11_indexed": baseline["models"]["indexed"],
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.fit:
        result_path.write_text(rendered, encoding="utf-8")
    elif result != read_json(result_path):
        raise ValueError("The persisted theory differs from its verified score.")
    if args.bundle is not None:
        args.bundle.write_bytes(archive)
    print(rendered, end="")


if __name__ == "__main__":
    main()
