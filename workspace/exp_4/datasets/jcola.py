import argparse
import subprocess
from hashlib import file_digest
from pathlib import Path
from random import Random
from statistics import mean

from llm_linguistics.collection import load_responses, prepare
from llm_linguistics.data import Item, Run, parse_json, read_json, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict

from ..cycle import REPO, ROOT, git, predictions_for, run_paths
from ..grammar import Grammar, Reference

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


def grammar_candidates(
    items: list[Item],
    valency: Path | None,
    inventory: Path | None,
    budgets: tuple[int, ...],
    *,
    case_ablation: bool = False,
    derive_verbs: bool = False,
) -> tuple[dict[str, Reference], dict]:
    grammar = Grammar()
    models: dict[str, Reference] = {"exp3": Reference(), "exp4": grammar}
    details = {}
    if valency is not None:
        from .lexical_coverage import DictionaryGrammar, candidates

        augmented, dictionary = candidates(
            grammar, [item.sentence for item in items], valency, derive_verbs=derive_verbs
        )
        models.update({name: model for name, model in augmented.items() if name != "closed"})
        valency_model = augmented["valency"]
        if case_ablation and isinstance(valency_model, DictionaryGrammar):
            models["valency_unrestricted"] = DictionaryGrammar(
                valency_model.entries, semantic_cases=False
            )
        details["contextual_dictionary"] = dictionary
    if inventory is not None:
        from .fixed_lexicon import models as fixed_models
        from .lexical_coverage import DERIVATION_MODES

        source = read_json(inventory)
        fixed, sizes = fixed_models(source, budgets, grammar)
        models.update(fixed)
        if derive_verbs:
            for _, desire in DERIVATION_MODES:
                derived, derived_sizes = fixed_models(
                    source, (max(budgets),), grammar, derive_verbs=True, desire=desire
                )
                models.update(derived)
                sizes.update(derived_sizes)
            factored, factored_sizes = fixed_models(
                source, (max(budgets),), grammar, derive_verbs=True, factor_paradigms=True
            )
            models.update(factored)
            sizes.update(factored_sizes)
        if case_ablation:
            unrestricted, _ = fixed_models(source, (max(budgets),), Grammar(semantic_cases=False))
            models.update({f"{name}_unrestricted": model for name, model in unrestricted.items()})
        with inventory.open("rb") as handle:
            checksum = file_digest(handle, "sha256").hexdigest()
        details["fixed_dictionary"] = {
            "inventory": str(inventory),
            "sha256": checksum,
            "lexical_sizes": sizes,
        }
    return models, details


def freeze(
    source: Path,
    fold: str,
    valency: Path | None = None,
    inventory: Path | None = None,
    budgets: tuple[int, ...] = (40, 120, 360),
    *,
    calibration: bool = False,
    case_ablation: bool = False,
    derive_verbs: bool = False,
) -> None:
    revision = git("rev-parse", "HEAD")
    inputs = [
        "src",
        "workspace/exp_2",
        "workspace/exp_3",
        ":(glob)workspace/exp_4/**/*.py",
        str(PLAN),
    ]
    if inventory is not None and inventory.resolve().is_relative_to(REPO):
        inputs.append(inventory.resolve().relative_to(REPO).as_posix())
    if git("status", "--porcelain", "--", *inputs):
        raise ValueError("Commit theory and JCoLA inputs before freezing predictions.")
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
    models, details = grammar_candidates(
        items, valency, inventory, budgets, case_ablation=case_ablation, derive_verbs=derive_verbs
    )
    run = prepare(
        items,
        backend="codex",
        language="ja",
        variety="現代標準日本語",
        seed=selection["seed"],
        batch_size=12,
    )
    predictions = predict(items, predictions_for(models))
    covered = {
        name: [item.id for item in items if model.segmentable(item.sentence)]
        for name, model in models.items()
    }
    if calibration:
        from .calibration import category, fit

        if fold == "diagnostic":
            raise ValueError("Calibration uses the diagnostic fold to predict a different fold.")
        diagnostic_path = EXTERNAL / "jcola_diagnostic"
        diagnostic = Run.load(diagnostic_path)
        responses = load_responses(diagnostic_path, diagnostic)
        if len(responses) != len(diagnostic.requests):
            raise ValueError("The diagnostic observations are incomplete.")
        fitted_models, _ = grammar_candidates(
            diagnostic.items,
            valency,
            inventory,
            budgets,
            case_ablation=case_ablation,
            derive_verbs=derive_verbs,
        )
        calibration_predictions = predict(diagnostic.items, predictions_for(fitted_models))
        training_ids = {item.id for item in diagnostic.items}
        fits = {}
        for name, fitted in fitted_models.items():
            training_covered = {
                item.id for item in diagnostic.items if fitted.segmentable(item.sentence)
            }
            rates = fit(training_ids, calibration_predictions[name], training_covered, responses)
            fits[name] = rates
            test_covered = set(covered[name])
            predictions[f"{name}_calibrated"] = {
                item.id: rates[category(item.id, predictions[name], test_covered)] for item in items
            }
        details["calibration"] = fits
    write_json(directory / "predictions.json", predictions)
    write_json(
        directory / "provenance.json",
        {
            "attribution": "Taiga Someya, Yushi Sugimoto and Yohei Oseki, JCoLA (2024)",
            "source": SOURCE,
            "source_revision": selection["source_revision"],
            "license": LICENSE,
            "theory_revision": revision,
            "items": provenance,
            "settings": details,
            "segmentable": covered,
        },
    )
    run.save(directory)
    print(len(items), "items", len(run.requests), "requests")


def score(fold: str) -> None:
    directory = EXTERNAL / f"jcola_{fold}"
    run = Run.load(directory)
    responses = load_responses(directory, run)
    provenance = read_json(directory / "provenance.json")
    predictions = read_json(directory / "predictions.json")
    report = evaluate(run, responses, predictions)
    observed = [
        (item, answer) for response in responses for item, answer in response.answers.items()
    ]
    positive = [item for item, answer in observed if answer]
    negative = [item for item, answer in observed if not answer]
    report["observed_class_counts"] = {"grammatical": len(positive), "ungrammatical": len(negative)}
    for name, values in predictions.items():
        sensitivity = mean(values[item] >= 0.5 for item in positive) if positive else None
        specificity = mean(values[item] < 0.5 for item in negative) if negative else None
        report["theories"][name].update(
            {
                "sensitivity": sensitivity,
                "specificity": specificity,
                "balanced_accuracy": mean((sensitivity, specificity))
                if sensitivity is not None and specificity is not None
                else None,
            }
        )
    report["paired_agreement"] = {}
    for name in predictions:
        variant = name.removesuffix("_calibrated")
        if variant == "exp3":
            continue
        reference = (
            variant.removesuffix("_unrestricted") if variant.endswith("_unrestricted") else "exp3"
        )
        if name.endswith("_calibrated"):
            reference = f"{reference}_calibrated"
        own = [(predictions[name][item] >= 0.5) == answer for item, answer in observed]
        baseline = [(predictions[reference][item] >= 0.5) == answer for item, answer in observed]
        report["paired_agreement"][name] = {
            "reference": reference,
            "model_only": sum(a and not b for a, b in zip(own, baseline, strict=True)),
            "reference_only": sum(b and not a for a, b in zip(own, baseline, strict=True)),
        }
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
    freeze_parser.add_argument("--fixed-inventory", type=Path)
    freeze_parser.add_argument("--fixed-budget", action="append", type=int)
    freeze_parser.add_argument("--calibrate", action="store_true")
    freeze_parser.add_argument("--case-ablation", action="store_true")
    freeze_parser.add_argument("--derive-verbs", action="store_true")
    score_parser = commands.add_parser("score")
    score_parser.add_argument("fold", choices=FOLDS)
    args = cli.parse_args()
    if args.command == "plan":
        plan(args.source, args.seed, args.covered, args.wide)
    elif args.command == "freeze":
        freeze(
            args.source,
            args.fold,
            args.valency,
            args.fixed_inventory,
            tuple(args.fixed_budget or (40, 120, 360)),
            calibration=args.calibrate,
            case_ablation=args.case_ablation,
            derive_verbs=args.derive_verbs,
        )
    else:
        score(args.fold)


if __name__ == "__main__":
    main()
