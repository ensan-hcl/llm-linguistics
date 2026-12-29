import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import file_digest
from importlib import metadata
from pathlib import Path

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, parse_json, read_json, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict
from workspace.exp_3 import lexicon

from ..cycle import REPO, git, predictions_for, run_paths
from ..grammar import Grammar
from .jcola import PLAN, SOURCE, rows, source_revision
from .lexical_coverage import (
    DERIVATION_MODES,
    DictionaryGrammar,
    LexicalToken,
    jmdict_valency,
    lexical_entries,
    tokenize,
)
from .paradigms import InflectionParadigms

BUDGETS = (40, 120, 360)
TRAIN_PATH = Path("data/jcola-v1.0/in_domain_train-v1.0.json")
TOKEN_POOLS = {
    "名詞": "noun",
    "代名詞": "noun",
    "動詞": "verb",
    "形容詞": "modifier",
    "形状詞": "modifier",
    "副詞": "modifier",
    "連体詞": "modifier",
}


def select(source: Path, valency_path: Path, output: Path) -> None:
    plan = read_json(PLAN)
    revision = source_revision(source)
    if plan["source_revision"] != revision:
        raise ValueError("JCoLA checkout differs from the fixed diagnostic and test plan.")
    validation_rows = {
        (domain, row["uid"]): row["sentence"]
        for domain in ("in_domain", "out_of_domain")
        for row in rows(source, domain)
    }
    excluded = {
        Grammar.normalize(validation_rows[entry["domain"], entry["uid"]])
        for fold in plan["folds"].values()
        for entry in fold
    }
    excluded.update(
        Grammar.normalize(item.sentence) for path in run_paths() for item in Run.load(path).items
    )
    training: dict[str, str] = {}
    for line in (source / TRAIN_PATH).read_text(encoding="utf-8").splitlines():
        sentence = parse_json(line)["sentence"]
        if not isinstance(sentence, str):
            raise ValueError("Expected a string in the JCoLA sentence column.")
        normalized = Grammar.normalize(sentence)
        if normalized and normalized not in excluded:
            training.setdefault(normalized, sentence)

    grammar = Grammar()
    known = (
        set(lexicon.NOUNS) | set(grammar.extra_nouns) | {entry.lemma for entry in lexicon.verbs()}
    )
    for group in ("NA", "NA_STAT", "A_plain_pos", "A_STAT_plain_pos", "ADV", "DET"):
        known.update(grammar.lexicon.get(group, ()))
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    representatives: dict[tuple[str, str], Counter[LexicalToken]] = defaultdict(Counter)
    for token in tokenize(training.values()):
        pool = TOKEN_POOLS.get(token.group)
        if pool is None or token.lemma in known or token.subtype == "数詞":
            continue
        counts[pool][token.lemma] += 1
        representatives[pool, token.lemma][token] += 1
    inventories: dict[str, list[tuple[int, LexicalToken]]] = {}
    for pool, frequencies in sorted(counts.items()):
        ranked = sorted(frequencies, key=lambda lemma: (-frequencies[lemma], lemma))[: max(BUDGETS)]
        inventories[pool] = [
            (frequencies[lemma], representatives[pool, lemma].most_common(1)[0][0])
            for lemma in ranked
        ]
    lexemes = {
        spelling
        for records in inventories.values()
        for _, token in records
        for spelling in (token.lemma, token.lemma.removesuffix("する"))
    }
    valency = {
        lemma: sorted(frames)
        for lemma, frames in jmdict_valency(valency_path).items()
        if lemma in lexemes
    }
    with valency_path.open("rb") as handle:
        checksum = file_digest(handle, "sha256").hexdigest()
    write_json(
        output,
        {
            "revision": git("rev-parse", "HEAD"),
            "source": f"{SOURCE}/blob/{revision}/{TRAIN_PATH}",
            "source_license": "https://creativecommons.org/licenses/by-sa/4.0/",
            "sentences": len(training),
            "sudachi": {
                name: metadata.version(name) for name in ("sudachipy", "sudachidict-small")
            },
            "jmdict_sha256": checksum,
            "jmdict_license": "https://www.edrdg.org/edrdg/licence.html",
            "pools": {
                name: [{"frequency": count, "token": asdict(token)} for count, token in contents]
                for name, contents in inventories.items()
            },
            "valency": valency,
        },
    )


def models(
    inventory: dict,
    budgets: tuple[int, ...],
    base: Grammar,
    *,
    derive_verbs: bool = False,
    desire: lexicon.DesireProjection = "forms",
    factor_paradigms: bool = False,
) -> tuple[dict[str, Grammar], dict]:
    found = {}
    sizes = {}
    valency = {lemma: set(frames) for lemma, frames in inventory["valency"].items()}
    for number in budgets:
        name = f"fixed_{number}"
        if factor_paradigms:
            name += "_paradigms"
        elif derive_verbs:
            name += {"forms": "_derived", "none": "_voice", "stem": "_factored"}[desire]
        tokens = [
            LexicalToken(**row["token"])
            for rows in inventory["pools"].values()
            for row in rows[:number]
        ]
        paradigms = InflectionParadigms() if factor_paradigms else None
        nominal, other = lexical_entries(
            tokens, base, valency, derive_verbs=derive_verbs, desire=desire, paradigms=paradigms
        )
        entries = nominal | other
        found[name] = DictionaryGrammar(
            entries, semantic_cases=base.semantic_cases, paradigms=paradigms
        )
        stored_paradigms = paradigms.size() if paradigms is not None else 0
        sizes[name] = {
            "lemma_entries": len(tokens),
            "surface_assignments": sum(map(len, entries.values())) + stored_paradigms,
            "total_lexical_assignments": sum(map(len, found[name].lexicon.values())),
        }
        if paradigms is not None:
            sizes[name]["inflection_paradigms"] = len(paradigms.endings)
    return found, sizes


def evaluate_budgets(
    inventory_file: Path, directory: Path, output: Path, *, derive_verbs: bool = False
) -> None:
    revision = git("rev-parse", "HEAD")
    base = Grammar()
    run = Run.load(directory)
    inventory = read_json(inventory_file)
    variants, sizes = models(inventory, BUDGETS, base)
    if derive_verbs:
        for _, desire in DERIVATION_MODES:
            derived, derived_sizes = models(
                inventory, BUDGETS, base, derive_verbs=True, desire=desire
            )
            variants.update(derived)
            sizes.update(derived_sizes)
        factored, factored_sizes = models(
            inventory, BUDGETS, base, derive_verbs=True, factor_paradigms=True
        )
        variants.update(factored)
        sizes.update(factored_sizes)
    hypotheses = {"closed": base, **variants}
    predictions = predict(run.items, predictions_for(hypotheses))
    report = evaluate(run, load_responses(directory, run), predictions)
    report["revision"] = revision
    report["inventory"] = inventory_file.relative_to(REPO).as_posix()
    report["lexical_sizes"] = sizes
    for name, model in hypotheses.items():
        report["theories"][name]["segmentable"] = sum(
            model.segmentable(item.sentence) for item in run.items
        )
    write_json(output, report)


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    train = commands.add_parser("select")
    train.add_argument("source", type=Path)
    train.add_argument("valency", type=Path)
    train.add_argument("output", type=Path)
    score = commands.add_parser("score")
    score.add_argument("inventory", type=Path)
    score.add_argument("run", type=Path)
    score.add_argument("output", type=Path)
    score.add_argument("--derive-verbs", action="store_true")
    args = parser.parse_args()
    if args.command == "select":
        select(args.source, args.valency, args.output)
    else:
        evaluate_budgets(
            args.inventory.resolve(), args.run, args.output, derive_verbs=args.derive_verbs
        )


if __name__ == "__main__":
    main()
