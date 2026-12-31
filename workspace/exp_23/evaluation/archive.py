import json
import lzma
from collections.abc import Collection, Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_linguistics.mdl import Example, pack_theory

from .observations import LANGUAGES

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "model"


def compact(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def repair_encodings(keys: Collection[Example]) -> tuple[bytes, bytes]:
    entries = sorted(f"{lang}\t{text}" for lang, text in keys)
    rows = []
    previous = ""
    for entry in entries:
        common = 0
        for left, right in zip(previous, entry, strict=False):
            if left != right:
                break
            common += 1
        rows.append((common, entry[common:]))
        previous = entry
    return b"\0" + compact(entries), b"\1" + lzma.compress(compact(rows), preset=9)


def sources(paths: Iterable[str]) -> dict[str, bytes]:
    selected = {"__init__.py": (MODEL / "__init__.py").read_bytes()}
    for relative in paths:
        path = MODEL / relative
        for file in path.iterdir() if path.is_dir() else (path,):
            if file.is_file() and file.suffix in {".py", ".bin", ".json"}:
                selected[str(file.relative_to(MODEL))] = file.read_bytes()
    return selected


def package(files: dict[str, bytes], module: str, factory: str) -> bytes:
    with TemporaryDirectory(prefix="exp23-mdl-", dir="/tmp") as directory:
        root = Path(directory)
        code = root / "theory"
        for name, content in files.items():
            path = code / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        return pack_theory(
            root,
            [f"theory/{name}" for name in files],
            {language: (f"theory.{module}", factory, language) for language in LANGUAGES},
        )


def fit_repairs(
    files: dict[str, bytes], module: str, factory: str, keys: Collection[Example]
) -> bytes:
    archives = (
        package(files | {"repairs.bin": data}, module, factory) for data in repair_encodings(keys)
    )
    return min(archives, key=len)
