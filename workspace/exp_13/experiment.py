import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from math import fsum, log2
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, pack_theory, predict
from workspace.compare_mdl import ROOT, corpus

from .grammar import JAPANESE, Grammar

HERE = Path(__file__).resolve().parent
RUNTIME = ("__init__.py", "grammar.py", "english.py", "japanese.py", "en.xz", "ja.xz")


def bundle(flips_data: bytes) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-exp13-") as directory:
        root = Path(directory)
        module = root / "exp13"
        module.mkdir()
        for name in RUNTIME:
            (module / name).write_bytes((HERE / name).read_bytes())
        (module / "flips.json").write_bytes(flips_data)
        files = [f"exp13/{name}" for name in (*RUNTIME, "flips.json")]
        return pack_theory(root, files, {"text": ("exp13.grammar", "Grammar")})


def corpus_counts() -> tuple[dict, dict[str, Counter[bool]]]:
    examples, answers, summary = corpus(ROOT, read_judgments=True, through=9)
    summary["judgments_sha256"] = sha256(bytes(answers)).hexdigest()
    counts: dict[str, Counter[bool]] = defaultdict(Counter)
    for (_, text), answer in zip(examples, answers, strict=True):
        counts[text][answer] += 1
    return summary, counts


def score(archive: bytes, counts: dict[str, Counter[bool]]) -> dict:
    examples: list[Example] = [("text", text) for text in sorted(counts)]
    Random(91702).shuffle(examples)
    answers = predict(archive, examples)
    residual = []
    for (_, text), answer in zip(examples, answers, strict=True):
        row = counts[text]
        if type(answer) is not bool or not row[answer]:
            raise ValueError(f"The repaired theory fails to match unanimous text {text!r}.")
        if len(row) == 2:
            residual.append(-log2(row[answer] / row.total()))
    bits = fsum(residual)
    return {
        "theory_zip_bytes": len(archive),
        "mixed_residual_bits": round(bits, 6),
        "total_bytes_equivalent": round(len(archive) + bits / 8, 6),
        "theory_zip_sha256": sha256(archive).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit or verify the exp13 structural theory.")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    summary, counts = corpus_counts()
    previous = read_json(HERE.parent / "exp_12" / "results.json")
    if summary != previous["corpus"]:
        raise ValueError("The observation corpus differs from exp12.")
    gold = {text: next(iter(row)) for text, row in counts.items() if len(row) == 1}
    path = HERE / "flips.json"
    result_path = HERE / "results.json"
    if args.fit:
        if not path.exists():
            path.write_text("[]\n", encoding="utf-8")
        grammar = Grammar()
        flips = [text for text, answer in sorted(gold.items()) if grammar.base(text) != answer]
        repair_data = json.dumps(flips, ensure_ascii=False, separators=(",", ":")).encode()
        path.write_bytes(repair_data)
    else:
        repair_data = path.read_bytes()
        flips = json.loads(repair_data)
    archive = bundle(repair_data)
    result = {
        "corpus": summary,
        "unanimous_texts": len(gold),
        "mixed_texts": len(counts) - len(gold),
        "repair_texts_by_language": {
            language: sum(bool(JAPANESE.search(text)) == (language == "ja") for text in flips)
            for language in ("en", "ja")
        },
        "model": score(archive, counts),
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
