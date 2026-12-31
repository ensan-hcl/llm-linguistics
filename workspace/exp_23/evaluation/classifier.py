from collections import deque
from math import exp, sqrt
from random import Random
from zlib import compressobj

from llm_linguistics.mdl import Example

from ..model.classifier.features import features
from ..model.fingerprints import FILTER_HEADER, fingerprint_hit, locations, table_value
from .archive import compact, package, sources
from .observations import LANGUAGES, Counts

SEED = 90731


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
    block_size = max(1, (13 * len(repairs) + 29) // 30)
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


BASE_SOURCES = (
    "classifier/__init__.py",
    "classifier/features.py",
    "classifier/linear.py",
)


def fit_weights(counts: Counts) -> tuple[bytes, list[dict[str, int]]]:
    groups = {lang: [key for key in counts if key[0] == lang] for lang in LANGUAGES}
    labels = {key: votes[True] / votes.total() for key, votes in counts.items()}
    locked = set(Random(SEED).sample(list(counts), len(counts) // 5))
    choices = []
    for width in (512, 1024, 2048):
        keys = {key: features(key[1], key[0], width) for key in counts}
        weights = {
            language: train(
                [(keys[key], labels[key]) for key in group if key not in locked], width, SEED
            )
            for language, group in groups.items()
        }
        correct = sum(
            (sum(weights[key[0]][i] - 128 for i in keys[key]) >= 0) == (labels[key] >= 0.5)
            for key in locked
        )
        choices.append({"width": width, "validation_correct": correct})
    width = max(choices, key=lambda row: (row["validation_correct"], -row["width"]))["width"]
    fitted = b"".join(
        train(
            [
                (features(text, lang, width), labels[(lang, text)])
                for lang, text in groups[language]
            ],
            width,
            SEED,
        )
        for language in LANGUAGES
    )
    return fitted, choices


def raw_files(weights: bytes) -> dict[str, bytes]:
    return sources((*BASE_SOURCES, "classifier/exact.py", "repairs.py")) | {
        "classifier/weights.bin": weights
    }


def deflated_size(data: bytes) -> int:
    compressor = compressobj(level=9, wbits=-15)
    return len(compressor.compress(data) + compressor.flush())


def guarded_filter(
    files: dict[str, bytes],
    module: str,
    factory: str,
    observed: list[Example],
    errors: set[Example],
) -> tuple[bytes, dict[str, int]]:
    repair_keys = sorted(f"{lang}\t{text}" for lang, text in errors)
    others = [f"{lang}\t{text}" for lang, text in observed if (lang, text) not in errors]
    runtime = sources(("filter_repair.py", "fingerprints.py"))
    best: tuple[int, dict[str, bytes], dict[str, int]] | None = None
    for bits in (6, 8, 10, 12):
        for seed in range(16):
            fitted = filter_table(repair_keys, bits, seed)
            if fitted is None:
                continue
            block_size, table = fitted
            vetoes = sorted(
                key for key in others if fingerprint_hit(table, key, block_size, bits, seed)
            )
            payload = {
                "filter.bin": FILTER_HEADER.pack(block_size, bits, seed) + table,
                "vetoes.json": compact(vetoes),
            }
            size = sum(map(deflated_size, payload.values()))
            if best is None or size < best[0]:
                best = (
                    size,
                    payload,
                    {"fingerprint_bits": bits, "hash_seed": seed, "veto_texts": len(vetoes)},
                )
    if best is None:
        raise ValueError("Could not construct the guarded filter.")
    _, payload, details = best
    return package(files | runtime | payload, module, factory), details
