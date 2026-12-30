import bz2
import json
import lzma
import zlib
from collections.abc import Callable, Iterable
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZipFile

from llm_linguistics.mdl import ENTRYPOINTS_FILE, pack_theory

from ..model.storage import ENCODINGS, HEADER, decode_groups

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / "model"
PACKAGE = "exp17_model"
FLIPS_MEMBER = f"{PACKAGE}/flips.bin"


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def pack_model(source: Path = MODEL) -> bytes:
    with TemporaryDirectory(prefix="exp17-model-") as directory:
        root = Path(directory)
        package = root / PACKAGE
        package.mkdir()
        members = []
        for path in sorted(source.iterdir()):
            if path.is_file() and path.suffix in {".py", ".json", ".bin"}:
                (package / path.name).write_bytes(path.read_bytes())
                members.append(f"{PACKAGE}/{path.name}")
        if not {f"{PACKAGE}/__init__.py", FLIPS_MEMBER} <= set(members):
            raise ValueError(f"Expected an exp17 model source directory at {source}.")
        return pack_theory(root, members, {"text": (PACKAGE, "Grammar")})


def parse_candidates(values: list[str]) -> dict[str, bytes]:
    candidates = {}
    for value in values:
        name, sep, path = value.partition("=")
        if not sep or not path or not name or name == "literal" or name in candidates:
            raise ValueError("Each candidate needs a distinct NAME=MODEL_DIRECTORY.")
        candidates[name] = pack_model(Path(path))
    return candidates


def bundle_package(archive: bytes, package: str) -> bytes:
    def bundle(root: Path, _entries: dict[str, tuple[str, ...]]) -> None:
        directory = root / package
        initializer = directory / "__init__.py"
        modules = {
            file.stem: file.read_text(encoding="utf-8")
            for file in sorted(directory.glob("*.py"))
            if file != initializer
        }
        payload = compact_json([modules, initializer.read_text(encoding="utf-8")])
        (directory / "sources.bz2").write_bytes(bz2.compress(payload))
        for name in modules:
            (directory / f"{name}.py").unlink()
        initializer.write_bytes((HERE / "bundle_runtime.py").read_bytes())

    return rewrite(archive, bundle)


def compact_json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def front_code(words: list[str]) -> list[str]:
    previous = ""
    coded = []
    for word in words:
        common = 0
        for left, right in zip(previous, word, strict=False):
            if left != right:
                break
            common += 1
        coded.append(chr(common + 1) + word[common:])
        previous = word
    return coded


def encode_repairs(keys: Iterable[str]) -> bytes:
    texts = list(keys)
    if any(not text or "\0" in text for text in texts):
        raise ValueError("Literal repairs require nonempty texts without NUL.")
    candidates = []
    codecs = {"bz2": bz2.compress, "xz": lzma.compress}
    for reverse, front_coded in product((False, True), repeat=2):
        words = sorted(text[::-1] if reverse else text for text in texts)
        stored = "\0".join(front_code(words) if front_coded else words)
        flags = int(reverse) | (2 if front_coded else 0)
        for encoding_index, encoding in enumerate(ENCODINGS):
            try:
                raw = stored.encode(encoding)
            except UnicodeEncodeError:
                continue
            if raw.decode(encoding) != stored:
                continue
            for format_name, compress in codecs.items():
                header = compact_json(
                    {
                        "counts": [len(words)],
                        "format": [format_name, encoding_index, flags],
                        "lzma": [],
                    }
                )
                candidates.append(HEADER.pack(len(header)) + header + compress(raw))
    return min(candidates, key=lambda payload: len(zlib.compress(payload, level=9)))


def rewrite(archive: bytes, change: Callable[[Path, dict[str, tuple[str, ...]]], None]) -> bytes:
    with TemporaryDirectory(prefix="exp17-repack-") as directory:
        root = Path(directory)
        with ZipFile(BytesIO(archive)) as source:
            source.extractall(root)
        manifest = root / ENTRYPOINTS_FILE
        entries = {name: tuple(value) for name, value in json.loads(manifest.read_bytes()).items()}
        change(root, entries)
        return pack_theory(
            root,
            [
                path.relative_to(root).as_posix()
                for path in root.rglob("*")
                if path.is_file() and path != manifest
            ],
            entries,
        )


def repair_keys(theory: bytes) -> set[str]:
    with ZipFile(BytesIO(theory)) as archive:
        (keys,), _ = decode_groups(archive.read(FLIPS_MEMBER))
    return set(keys)


def replace_member(theory: bytes, member: str, payload: bytes) -> bytes:
    def replace(root: Path, _entries: dict[str, tuple[str, ...]]) -> None:
        (root / member).write_bytes(payload)

    return rewrite(theory, replace)


def replace_repairs(theory: bytes, keys: set[str]) -> bytes:
    return replace_member(theory, FLIPS_MEMBER, encode_repairs(keys))


def with_test_repairs(theory: bytes, exceptions: list[str]) -> bytes:
    if not exceptions:
        return theory

    def add_repairs(root: Path, entries: dict[str, tuple[str, ...]]) -> None:
        (root / "holdout_repair.py").write_bytes((HERE / "repair.py").read_bytes())
        (root / "holdout.json").write_bytes(compact_json([entries, sorted(exceptions)]))
        entries.clear()
        entries["text"] = ("holdout_repair", "Grammar")

    return rewrite(theory, add_repairs)


class Archives:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def save(self, archive: bytes) -> str:
        checksum = digest(archive)
        path = self.directory / f"{checksum}.zip"
        if not path.exists():
            self.directory.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=self.directory, delete=False) as writer:
                temporary = Path(writer.name)
                writer.write(archive)
            try:
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
        if self.load(checksum) != archive:
            raise ValueError(f"Unexpected content for archive {checksum}.")
        return checksum

    def load(self, checksum: str) -> bytes:
        data = (self.directory / f"{checksum}.zip").read_bytes()
        if digest(data) != checksum:
            raise ValueError(f"Invalid archived model: {checksum}.")
        return data
