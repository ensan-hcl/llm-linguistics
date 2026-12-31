import json
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_linguistics.mdl import pack_theory

from .observations import LANGUAGES

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "model"


def compact(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def package(files: dict[str, bytes], module: str, factory: str) -> bytes:
    with TemporaryDirectory(prefix="exp24-mdl-", dir="/tmp") as directory:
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
