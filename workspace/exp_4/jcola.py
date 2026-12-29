import argparse
import subprocess
from pathlib import Path
from random import Random

from llm_linguistics.collection import load_responses, prepare
from llm_linguistics.data import Item, Run, parse_json, read_json, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict

from .cycle import ROOT, git, predictions_for, run_paths
from .grammar import Grammar, Reference

SOURCE = "https://github.com/osekilab/JCoLA"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
DOMAINS = ("in_domain", "out_of_domain")
FOLDS = ("diagnostic", "holdout")
EXTERNAL = ROOT / "external"
PLAN = EXTERNAL / "jcola_plan.json"


def source_revision(source: Path) -> str:
    return subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()


def rows(source: Path, domain: str) -> list[dict]:
    path = source / "data" / "jcola-v1.0" / f"{domain}_valid-v1.0.json"
    return [parse_json(line) for line in path.read_text(encoding="utf-8").splitlines()]


def plan(source: Path, seed: int, covered: int, wide: int) -> None:
    reference = Reference()
    random = Random(seed)
    used = {
        reference.normalize(item.sentence) for path in run_paths() for item in Run.load(path).items
    }
    folds: dict[str, list[dict]] = {name: [] for name in FOLDS}
    for domain in DOMAINS:
        available = []
        for record in rows(source, domain):
            normalized = reference.normalize(record["sentence"])
            if normalized and normalized not in used:
                used.add(normalized)
                available.append(record)
        random.shuffle(available)
        segmentable = [record for record in available if reference.segmentable(record["sentence"])]
        count = min(covered, len(segmentable) // len(FOLDS))
        chosen = {record["uid"] for record in segmentable[: len(FOLDS) * count]}
        broad = [record for record in available if record["uid"] not in chosen]
        for fold, index in zip(FOLDS, range(len(FOLDS)), strict=True):
            for stratum, pool, size in (("covered", segmentable, count), ("wide", broad, wide)):
                folds[fold].extend(
                    {"domain": domain, "stratum": stratum, "uid": record["uid"]}
                    for record in pool[index * size : (index + 1) * size]
                )
    write_json(
        PLAN,
        {
            "source": SOURCE,
            "source_revision": source_revision(source),
            "license": LICENSE,
            "theory_revision": git("rev-parse", "HEAD"),
            "seed": seed,
            "folds": folds,
            "selection": (
                "Shuffle unused validation sentences within each domain. "
                "Sample equal covered subsets and draw wide subsets from the remaining items."
            ),
        },
    )


def freeze(source: Path, fold: str, valency: Path | None = None) -> None:
    selection = read_json(PLAN)
    if source_revision(source) != selection["source_revision"]:
        raise ValueError("JCoLA checkout does not match the frozen sample plan.")
    available = {(domain, row["uid"]): row for domain in DOMAINS for row in rows(source, domain)}
    entries = selection["folds"][fold].copy()
    Random(selection["seed"]).shuffle(entries)
    items = []
    provenance = {}
    for index, entry in enumerate(entries, 1):
        row = available[entry["domain"], entry["uid"]]
        item_id = f"j{index:04}"
        items.append(Item(item_id, row["sentence"], f"{entry['domain']}/{entry['stratum']}"))
        provenance[item_id] = entry | {"reference_acceptability": row["label"]}

    directory = EXTERNAL / f"jcola_{fold}"
    if directory.exists():
        raise ValueError(f"Run already exists: {directory}")
    grammar = Grammar()
    models: dict[str, Reference] = {"exp3": Reference(), "exp4": grammar}
    dictionary = None
    if valency is not None:
        from .lexical_coverage import candidates

        augmented, dictionary = candidates(grammar, [item.sentence for item in items], valency)
        models.update({name: model for name, model in augmented.items() if name != "closed"})
    run = prepare(
        items,
        backend="codex",
        language="ja",
        variety="現代標準日本語",
        seed=selection["seed"],
        batch_size=12,
    )
    predictions = predict(items, predictions_for(models))
    run.save(directory)
    write_json(directory / "predictions.json", predictions)
    write_json(
        directory / "provenance.json",
        {
            "attribution": "Taiga Someya, Yushi Sugimoto and Yohei Oseki, JCoLA (2024)",
            "source": SOURCE,
            "source_revision": selection["source_revision"],
            "license": LICENSE,
            "theory_revision": git("rev-parse", "HEAD"),
            "items": provenance,
            "dictionary": dictionary,
            "segmentable": {
                name: [item.id for item in items if model.segmentable(item.sentence)]
                for name, model in models.items()
            },
        },
    )
    print(len(items), "items", len(run.requests), "requests")


def score(fold: str) -> None:
    directory = EXTERNAL / f"jcola_{fold}"
    run = Run.load(directory)
    responses = load_responses(directory, run)
    provenance = read_json(directory / "provenance.json")
    report = evaluate(run, responses, read_json(directory / "predictions.json"))
    report["dataset_reference_agreement"] = {
        condition: sum(
            report["items"][item.id]["grammaticality"]
            == int(provenance["items"][item.id]["reference_acceptability"])
            for item in run.items
            if item.condition == condition
        )
        for condition in sorted({item.condition for item in run.items})
    }
    write_json(directory / "report.json", report)


def main() -> None:
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest="command", required=True)
    select = commands.add_parser("plan")
    select.add_argument("source", type=Path)
    select.add_argument("--seed", type=int, required=True)
    select.add_argument("--covered", type=int, default=24)
    select.add_argument("--wide", type=int, default=36)
    freeze_parser = commands.add_parser("freeze")
    freeze_parser.add_argument("source", type=Path)
    freeze_parser.add_argument("fold", choices=FOLDS)
    freeze_parser.add_argument("--valency", type=Path)
    score_parser = commands.add_parser("score")
    score_parser.add_argument("fold", choices=FOLDS)
    args = cli.parse_args()
    if args.command == "plan":
        plan(args.source, args.seed, args.covered, args.wide)
    elif args.command == "freeze":
        freeze(args.source, args.fold, args.valency)
    else:
        score(args.fold)


if __name__ == "__main__":
    main()
