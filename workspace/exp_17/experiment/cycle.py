import argparse
import json
from collections.abc import Mapping
from pathlib import Path
from typing import TypedDict

from llm_linguistics.collection import DEFAULT_MODEL, prepare
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.mdl import predict

from ..analysis.errors import compare_forecasts, describe_errors, errors_in
from ..evaluation.archive import Archives, digest, pack_model
from ..evaluation.scoring import fit_repairs, score_batch
from .collection import RequestPacer, collect
from .observations import Batch, History, through_exp16
from .sampling import PER_LANGUAGE, SEED, SOURCE_HASHES, VARIETIES, key, pool, sample

Pools = dict[str, dict[str, tuple[str, str]]]


class FrozenModel(TypedDict):
    archive_sha256: str
    theory_bytes: int
    mixed_bits: float
    training_mdl_bytes: float
    forecasts: list[bool]
    removed_literal_keys: list[str]
    introduced_literal_keys: list[str]


def write_snapshot(path: Path, value: object) -> None:
    if path.exists():
        if read_json(path) != value:
            raise ValueError(f"Recorded inputs or results changed at {path}.")
    else:
        write_json(path, value)


def create_runs(directory: Path, cycle: int, history: History, pools: Pools) -> dict[str, Run]:
    seen = {key(text) for text in history.counts}
    runs = {}
    for language, variety in VARIETIES.items():
        path = directory / language
        items = sample(pools[language], seen, cycle, language)
        manifest = path / "manifest.json"
        expected = prepare(
            items, backend="codex", language=language, variety=variety, seed=SEED + cycle
        )
        if manifest.exists():
            if Run.load(path) != expected:
                raise ValueError(f"Recorded prompts changed at {path}.")
        else:
            expected.save(path)
        runs[language] = expected
        seen.update(key(item.sentence) for item in items)
    return runs


def freeze(
    directory: Path,
    history: History,
    runs: Mapping[str, Run],
    archives: Archives,
    theories: Mapping[str, bytes],
) -> dict:
    path = directory / "frozen.json"
    examples = [("text", item.sentence) for run in runs.values() for item in run.items]
    if path.exists():
        frozen = read_json(path)
        if frozen["training_sha256"] != history.digest:
            raise ValueError(f"The frozen round uses a different training corpus: {directory}.")
        for details in frozen["models"].values():
            archived = archives.load(details["archive_sha256"])
            if details["forecasts"] != predict(archived, examples):
                raise ValueError(f"Frozen forecasts changed at {directory}.")
        return frozen
    fitted: dict[str, FrozenModel] = {}
    keys_by_model = {}
    for name, archive in theories.items():
        result, cost, keys = fit_repairs(archive, history.counts)
        keys_by_model[name] = keys
        fitted[name] = {
            "archive_sha256": archives.save(result),
            "theory_bytes": cost.theory_bytes,
            "mixed_bits": round(cost.mixed_bits, 6),
            "training_mdl_bytes": cost.mdl_bytes,
            "forecasts": predict(result, examples),
            "removed_literal_keys": [],
            "introduced_literal_keys": [],
        }
    literal = keys_by_model["literal"]
    for name, details in fitted.items():
        keys = keys_by_model[name]
        details["removed_literal_keys"] = sorted(literal - keys)
        details["introduced_literal_keys"] = sorted(keys - literal)
    adopted = min(fitted, key=lambda name: fitted[name]["training_mdl_bytes"])
    frozen = {"training_sha256": history.digest, "adopted": adopted, "models": fitted}
    write_json(path, frozen)
    return frozen


def settle(
    directory: Path, history: History, archives: Archives, frozen: dict
) -> tuple[dict, bytes]:
    batch = Batch.load(directory, history)
    adopted = frozen["adopted"]
    models = frozen["models"]
    scores = {}
    for name, details in models.items():
        archive = archives.load(details["archive_sha256"])
        scores[name] = score_batch(
            archive, batch, details["forecasts"], details["training_mdl_bytes"]
        )
    selected = models[adopted]
    report = {
        "test_texts": len(batch.item_order),
        "adopted": adopted,
        "models": scores,
        "adopted_errors": describe_errors(errors_in(batch, selected["forecasts"])),
        "change_from_literal": compare_forecasts(
            batch, models["literal"]["forecasts"], selected["forecasts"]
        ),
    }
    write_snapshot(directory / "score.json", report)
    history.add(batch.response_order, fresh=True)
    return report, archives.load(selected["archive_sha256"])


def save_summary(path: Path, reports: list[dict], history: History) -> None:
    texts, judgments = history.size
    summary = {
        "completed_cycles": len(reports),
        "test_texts": sum(report["test_texts"] for report in reports),
        "correct": sum(report["models"][report["adopted"]]["correct"] for report in reports),
        "training_texts": texts,
        "training_judgments": judgments,
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def parse_candidates(values: list[str]) -> dict[str, bytes]:
    candidates = {}
    for value in values:
        name, sep, path = value.partition("=")
        if not sep or not path or not name or name == "literal" or name in candidates:
            raise ValueError("Each candidate needs a distinct NAME=MODEL_DIRECTORY.")
        candidates[name] = pack_model(Path(path))
    return candidates


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("blimp", type=Path)
    parser.add_argument("jcola", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cycles", type=int, default=50)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--candidate", action="append", default=[])
    parser.add_argument("--prepare-only", action="store_true")


def run(args: argparse.Namespace) -> None:
    if min(args.workers, args.cycles) < 1:
        raise ValueError("--workers and --cycles must be positive.")
    out = args.output
    archive_store = Archives(out / "models")
    history = through_exp16()
    origin = pack_model()
    texts, judgments = history.size
    protocol = {
        "model": DEFAULT_MODEL,
        "effort": "low",
        "backend": "codex",
        "batch_size": 1,
        "batch_per_language": PER_LANGUAGE,
        "source_sha256": SOURCE_HASHES,
        "seed": SEED,
        "initial_training_sha256": history.digest,
        "initial_training_texts": texts,
        "initial_training_judgments": judgments,
        "initial_archive_sha256": digest(origin),
    }
    write_snapshot(out / "protocol.json", protocol)
    sampled_from = {"en": pool("en", args.blimp), "ja": pool("ja", args.jcola)}
    alternatives = parse_candidates(args.candidate)
    reports = []
    pacer = RequestPacer()
    current = origin
    for number in range(1, args.cycles + 1):
        directory = out / "rounds" / f"{number:02}"
        runs = create_runs(directory, number, history, sampled_from)
        frozen = freeze(
            directory, history, runs, archive_store, {"literal": current, **alternatives}
        )
        if not (directory / "score.json").exists():
            if args.prepare_only:
                print(f"Frozen forecasts at {directory}.")
                return
            collect(directory, runs, pacer, args.workers)
        report, current = settle(directory, history, archive_store, frozen)
        reports.append(report)
        save_summary(out / "results.json", reports, history)
        selected = report["models"][report["adopted"]]
        print(
            f"Cycle {number:02}: {report['adopted']}, "
            f"{selected['correct']}/{report['test_texts']}, "
            f"{selected['mdl_bytes']:.0f} B",
            flush=True,
        )
    final, cost, repairs = fit_repairs(current, history.counts)
    write_snapshot(
        out / "final.json",
        {
            "archive_sha256": archive_store.save(final),
            "training_sha256": history.digest,
            "training_mdl_bytes": cost.mdl_bytes,
            "literal_keys": len(repairs),
        },
    )
