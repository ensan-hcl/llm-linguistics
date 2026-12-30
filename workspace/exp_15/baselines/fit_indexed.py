from pathlib import Path
from tempfile import TemporaryDirectory

from llm_linguistics.mdl import pack_theory

from .indexed import HEADER, mask

HERE = Path(__file__).resolve().parent


def bundle(data: bytes) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-exp15-indexed-") as directory:
        root = Path(directory)
        (root / "grammar.py").write_bytes((HERE / "indexed.py").read_bytes())
        (root / "rules.bin").write_bytes(data)
        return pack_theory(root, ("grammar.py", "rules.bin"), {"text": ("grammar", "Grammar")})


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
                size = len(bundle(data))
                if best is None or size < best[0]:
                    best = size, {"width": width, "degree": degree, "seed": seed}, data
    if best is None:
        raise ValueError("Could not construct an exact text-indexed repair table.")
    return best[1], best[2]
