import json
import subprocess
import sys
import zlib
from collections.abc import Iterable, Mapping, Sequence
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

Entrypoints = Mapping[str, tuple[str, ...]]
Example = tuple[str, str]
ENTRYPOINTS_FILE = "entrypoints.json"


def pack_theory(root: Path, paths: Iterable[str], entrypoints: Entrypoints) -> bytes:
    """Package source files and the language-specific constructors needed to run them."""
    files = {path: (root / path).read_bytes() for path in paths}
    files[ENTRYPOINTS_FILE] = json.dumps(
        entrypoints, sort_keys=True, separators=(",", ":")
    ).encode()
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for path, contents in sorted(files.items()):
            entry = ZipInfo(path)
            entry.create_system = 3
            archive.writestr(entry, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def predict(theory: bytes, examples: Sequence[Example]) -> list[bool]:
    """Run only the archived theory, with the shared runtime and the example text."""
    unique = list(dict.fromkeys(examples))
    shared_source = Path(__file__).resolve().parents[1]
    worker = (
        "import sys; sys.path[:0] = sys.argv[1:]; "
        "from llm_linguistics.mdl import _prediction_worker; _prediction_worker()"
    )
    with TemporaryDirectory(prefix="llm-linguistics-mdl-") as directory:
        with ZipFile(BytesIO(theory)) as archive:
            archive.extractall(directory)
        completed = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", worker, str(shared_source), directory],
            cwd=directory,
            input=json.dumps(unique, ensure_ascii=False),
            encoding="utf-8",
            stdout=subprocess.PIPE,
            check=True,
        )
    by_example = dict(zip(unique, json.loads(completed.stdout), strict=True))
    return [by_example[example] for example in examples]


def _prediction_worker() -> None:
    entrypoints = json.loads(Path(ENTRYPOINTS_FILE).read_bytes())
    models = {}
    for language, (module, factory, *args) in entrypoints.items():
        models[language] = getattr(import_module(module), factory)(*args)
    predictions = [
        models[language].accepts(sentence) for language, sentence in json.load(sys.stdin)
    ]
    json.dump(predictions, sys.stdout)


def encode_corrections(predictions: Sequence[bool], observed: Sequence[bool]) -> bytes:
    """Pack an XOR mask, with the earliest judgment in the low bit of each byte."""
    mask = bytearray((len(predictions) + 7) // 8)
    for index, (predicted, actual) in enumerate(zip(predictions, observed, strict=True)):
        if predicted != actual:
            mask[index // 8] |= 1 << (index % 8)
    return zlib.compress(mask, level=9)


def apply_corrections(predictions: Sequence[bool], corrections: bytes) -> list[bool]:
    mask = zlib.decompress(corrections)
    count = len(predictions)
    if len(mask) != (count + 7) // 8 or (count % 8 and mask[-1] >> (count % 8)):
        raise ValueError("Correction mask does not match the judgment slots.")
    return [
        predicted ^ bool(mask[index // 8] & (1 << (index % 8)))
        for index, predicted in enumerate(predictions)
    ]
