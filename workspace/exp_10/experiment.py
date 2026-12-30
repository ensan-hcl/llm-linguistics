import argparse
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from math import fsum, log2
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from llm_linguistics.data import read_json
from llm_linguistics.mdl import Example, pack_theory, predict
from workspace.compare_mdl import ROOT, corpus

from .grammar import language
from .induction import candidates, description, induce, json_bytes

HERE = Path(__file__).resolve().parent
LANGUAGES = ("en", "ja")


def bundle(model: dict) -> bytes:
    with TemporaryDirectory(prefix="llm-linguistics-exp10-") as directory:
        path = Path(directory)
        (path / "grammar.py").write_bytes((HERE / "grammar.py").read_bytes())
        (path / "rules.json").write_bytes(json_bytes(model))
        entrypoints = {lang: ("grammar", "Grammar") for lang in LANGUAGES}
        return pack_theory(path, ("grammar.py", "rules.json"), entrypoints)


def score(model: dict, counts: dict[str, Counter[bool]]) -> dict:
    archive = bundle(model)
    queries: list[Example] = [(language(text), text) for text in sorted(counts)]
    Random(90728).shuffle(queries)
    answers = predict(archive, queries)
    residuals = []
    for (_, text), answer in zip(queries, answers, strict=True):
        observed = counts[text]
        if type(answer) is not bool or not observed[answer]:
            raise ValueError(f"The theory misses a unanimous judgment for {text!r}.")
        if len(observed) == 2:
            residuals.append(-log2(observed[answer] / observed.total()))
    bits = fsum(residuals)
    with ZipFile(BytesIO(archive)) as source:
        model_bytes = source.getinfo("rules.json").compress_size
    return {
        "theory_zip_bytes": len(archive),
        "rules_compressed_bytes": model_bytes,
        "mixed_residual_bits": round(bits, 6),
        "total_bits": round(8 * len(archive) + bits, 6),
        "total_bytes_equivalent": round(len(archive) + bits / 8, 6),
        "theory_zip_sha256": sha256(archive).hexdigest(),
        "by_language": {
            lang: {
                "default": model[lang]["default"],
                "general_rules": len(model[lang]["patterns"]),
                "sentence_exceptions": len(model[lang]["exceptions"]),
            }
            for lang in LANGUAGES
        },
    }


def fit(counts: dict[str, Counter[bool]]) -> tuple[dict, dict]:
    models: dict[str, dict] = {"literal": {}, "contiguous": {}, "ordered": {}}
    for lang in LANGUAGES:
        texts = [
            text for text in sorted(counts) if language(text) == lang and len(counts[text]) == 1
        ]
        truth = sum(1 << i for i, text in enumerate(texts) if counts[text][True])
        inverse = truth ^ ((1 << len(texts)) - 1)
        literal = [
            description(texts, 0, [], truth),
            description(texts, 1, [], inverse),
        ]
        models["literal"][lang] = min(literal, key=lambda model: len(bundle({lang: model})))
        for name, pairs in (("contiguous", False), ("ordered", True)):
            rules = candidates(texts, truth, lang, pairs=pairs)
            attempts = [induce(texts, truth, rules, default) for default in (0, 1)]
            models[name][lang] = min(attempts, key=lambda row: row[1])[0]
            print(f"{lang} {name}: {len(models[name][lang]['patterns'])} rules", file=sys.stderr)
    scores = {name: score(model, counts) for name, model in models.items()}
    selected = min(scores, key=lambda name: scores[name]["total_bits"])
    return models[selected], {"selected": selected, "candidates": scores}


def main() -> None:
    parser = argparse.ArgumentParser(description="Compress binary theories by sharing text rules.")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    examples, observed, summary = corpus(ROOT, read_judgments=True, through=9)
    summary["judgments_sha256"] = sha256(bytes(observed)).hexdigest()
    baseline = read_json(HERE.parent / "exp_9" / "exact_query_results.json")
    if summary != baseline["corpus"]:
        raise ValueError("The observation corpus differs from the exp9 comparison.")

    counts: dict[str, Counter[bool]] = defaultdict(Counter)
    for (lang, text), answer in zip(examples, observed, strict=True):
        if language(text) != lang:
            raise ValueError(f"Could not infer the language of {text!r} from the text alone.")
        counts[text][answer] += 1

    if args.fit:
        model, search = fit(counts)
        report = {
            "corpus": summary,
            "binary_texts": sum(len(labels) == 1 for labels in counts.values()),
            "mixed_texts": sum(len(labels) == 2 for labels in counts.values()),
            "baselines": baseline["models"],
            **search,
        }
        (HERE / "rules.json").write_text(
            json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (HERE / "results.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    else:
        model = read_json(HERE / "rules.json")
        report = read_json(HERE / "results.json")
        if score(model, counts) != report["candidates"][report["selected"]]:
            raise ValueError("The persisted theory differs from its verified score.")
    if args.bundle is not None:
        args.bundle.write_bytes(bundle(model))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
