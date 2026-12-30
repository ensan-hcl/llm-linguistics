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


def predict(
    theory: bytes, examples: Sequence[Example], *, segmentability: bool = False
) -> list[bool]:
    """Run only the archived theory, with the shared runtime and the example text."""
    unique = list(dict.fromkeys(examples))
    shared_source = Path(__file__).resolve().parents[1]
    worker = (
        "import sys; sys.path[:0] = sys.argv[1:3]; "
        "from llm_linguistics.mdl import _prediction_worker; _prediction_worker(sys.argv[3] == '1')"
    )
    with TemporaryDirectory(prefix="llm-linguistics-mdl-") as directory:
        with ZipFile(BytesIO(theory)) as archive:
            archive.extractall(directory)
        completed = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-B",
                "-c",
                worker,
                str(shared_source),
                directory,
                str(int(segmentability)),
            ],
            cwd=directory,
            input=json.dumps(unique, ensure_ascii=False),
            encoding="utf-8",
            stdout=subprocess.PIPE,
            check=True,
        )
    by_example = dict(zip(unique, json.loads(completed.stdout), strict=True))
    return [by_example[example] for example in examples]


def _prediction_worker(segmentability: bool) -> None:
    entrypoints = json.loads(Path(ENTRYPOINTS_FILE).read_bytes())
    models = {}
    for language, (module, factory, *args) in entrypoints.items():
        model = getattr(import_module(module), factory)(*args)
        models[language] = model.segmentable if segmentability else model.accepts
    predictions = [models[language](sentence) for language, sentence in json.load(sys.stdin)]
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


Probability = tuple[int, int]


def encode_answers(probabilities: Iterable[Probability], observed: Iterable[bool]) -> bytes:
    """Encode Boolean outcomes in an exact arithmetic interval, rounded to whole bytes."""
    lower, width, scale = 0, 1, 1
    for (positive, total), answer in zip(probabilities, observed, strict=True):
        if not 0 <= positive <= total or total == 0:
            raise ValueError("Expected a probability as a nonnegative numerator and denominator.")
        negative = total - positive
        weight = positive if answer else negative
        if weight == 0:
            raise ValueError("The model assigns zero probability to an observed answer.")
        if weight == total:
            continue
        lower = lower * total + (width * negative if answer else 0)
        width *= weight
        scale *= total

    size = max(0, (scale.bit_length() - width.bit_length()) // 8)
    while True:
        units = 1 << (8 * size)
        encoded = (lower * units + scale - 1) // scale
        if (encoded + 1) * scale <= (lower + width) * units:
            return encoded.to_bytes(size, "big")
        size += 1


def decode_answers(probabilities: Iterable[Probability], encoded: bytes) -> list[bool]:
    numerator = int.from_bytes(encoded, "big")
    denominator = 1 << (8 * len(encoded))
    answers = []
    for positive, total in probabilities:
        if not 0 <= positive <= total or total == 0:
            raise ValueError("Expected a probability as a nonnegative numerator and denominator.")
        if positive in (0, total):
            answers.append(positive == total)
            continue
        scaled = numerator * total
        boundary = denominator * (total - positive)
        answer = scaled >= boundary
        answers.append(answer)
        if answer:
            numerator = scaled - boundary
            denominator *= positive
        else:
            numerator, denominator = scaled, boundary
    return answers
