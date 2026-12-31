from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TypedDict

from llm_linguistics.data import read_json, write_json

from .cycle import FOCI, ROUNDS, freeze
from .evaluation.archive import ROOT
from .evaluation.fit import REFERENCE, Fit, assert_reference_sources, reference_details, verify
from .evaluation.observations import through_exp22
from .observe import batch, collect
from .sampling import VARIETY


class FamilyErrors(TypedDict):
    overaccept: int
    underaccept: int
    examples: list[dict[str, str | bool]]


class Prequential(TypedDict):
    texts: int
    correct: int
    reference_correct: int
    errors_by_family: dict[str, FamilyErrors]


def prequential(
    directory: Path, rows: list[tuple[str, str, str, str, bool]]
) -> dict[str, Prequential]:
    frozen = read_json(directory / "predictions.json")
    results: dict[str, Prequential] = {
        lang: {"texts": 0, "correct": 0, "reference_correct": 0, "errors_by_family": {}}
        for lang in VARIETY
    }
    for lang, key, text, condition, answer in rows:
        group = results[lang]
        group["texts"] += 1
        guess = frozen["predictions"][key]
        group["correct"] += guess == answer
        group["reference_correct"] += frozen["reference_predictions"][key] == answer
        if guess != answer:
            details = group["errors_by_family"].setdefault(
                condition, {"overaccept": 0, "underaccept": 0, "examples": []}
            )
            details["overaccept" if guess else "underaccept"] += 1
            if len(details["examples"]) < 3:
                details["examples"].append({"text": text, "prediction": guess, "judgment": answer})
    return results


def run(rounds: int, workers: int, interval: float, *, online: bool) -> None:
    assert_reference_sources()
    corpus = through_exp22()
    original = corpus.counts
    counts = original.copy()
    fit = Fit(original)
    reference = REFERENCE.read_bytes()
    archive = reference
    prior: tuple[str, ...] = ()
    visits: Counter[str] = Counter()
    sessions = set()
    reports = []
    reference_path = ROOT / "reference" / "report.json"
    if not reference_path.exists():
        write_json(reference_path, reference_details(original, fit))
    for number, focus in enumerate(FOCI[:rounds], 1):
        directory = freeze(number, counts, archive, reference)
        observation = directory / "fit.json"
        if online and not observation.exists():
            collect(directory, workers=workers, interval=interval)
        rows = batch(directory, sessions)
        counts.update({(lang, text): Counter({answer: 1}) for lang, _, text, _, answer in rows})
        unseen = prequential(directory, rows)
        if observation.exists():
            report = read_json(observation)
            prior = tuple(report["adopted"])
            if report["prequential"] != unseen:
                raise ValueError(f"Observed score changed in {directory}.")
            archive = (directory / "after.zip").read_bytes()
        else:
            prior, archives, report = fit.compare(counts, prior, focus, number, visits[focus])
            if number == rounds:
                checks = [
                    (archives["after"], counts),
                    (archives["fixed"], original),
                    (archives["fixed_fingerprint"], original),
                    (archives["cumulative_fingerprint"], counts),
                ]
            else:
                latest = {(lang, text): counts[lang, text] for lang, _, text, _, _ in rows}
                checks = [(archives["after"], latest)]
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda job: verify(*job), checks))
            for name, data in archives.items():
                target = directory / f"{name}.zip"
                if target.exists() and target.read_bytes() != data:
                    raise ValueError(f"Archive drift in {target}.")
                if not target.exists():
                    target.write_bytes(data)
            report["prequential"] = unseen
            write_json(observation, report)
            archive = archives["after"]
        visits[focus] += 1
        reports.append(report)
        correct = sum(group["correct"] for group in unseen.values())
        winner = next(
            candidate for candidate in report["candidates"] if candidate["features"] == list(prior)
        )
        print(
            f"round {number:02}/{rounds} · unseen {correct}/150 · "
            f"fixed {winner['fixed']['mdl_bytes']:.2f} B · "
            f"cumulative {winner['cumulative']['mdl_bytes']:.2f} B · {list(prior)}",
            flush=True,
        )
        result = {
            "fixed_corpus_sha256": corpus.digest,
            "fixed_corpus": corpus.size,
            "new_texts": len(counts) - len(original),
            "target_rounds": rounds,
            "reference": read_json(reference_path),
            "rounds": reports,
        }
        target = ROOT / "results.json"
        draft = target.with_suffix(".tmp")
        if draft.exists():
            draft.unlink()
        write_json(draft, result)
        draft.replace(target)


def main() -> None:
    parser = ArgumentParser(description="Run the trilingual exp25 grammar refinement rounds.")
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--collect", action="store_true")
    options = parser.parse_args()
    if not (1 <= options.rounds <= ROUNDS and options.workers >= 1 and options.interval >= 0):
        parser.error("Expected 1–20 rounds, positive workers and a nonnegative interval.")
    run(options.rounds, options.workers, options.interval, online=options.collect)


if __name__ == "__main__":
    main()
