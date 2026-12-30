import argparse
import json
import subprocess
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from random import Random
from unicodedata import normalize
from zipfile import ZipFile

from llm_linguistics.collection import DEFAULT_MODEL, load_responses, prepare
from llm_linguistics.data import Item, Run, read_json, write_json
from llm_linguistics.mdl import ENTRYPOINTS_FILE, Example, predict
from workspace.compare_mdl import ROOT, corpus

HERE = Path(__file__).resolve().parent
VARIETIES = {"en": "standard contemporary English", "ja": "現代標準日本語"}
PAIRS_PER_LANGUAGE = 25
REPEATS = 3


def sentence_key(text: str) -> str:
    return " ".join(normalize("NFKC", text).casefold().split()).rstrip(".?!。！？")


def model_paths(options: list[str]) -> dict[str, Path]:
    paths = {}
    for option in options:
        name, separator, path = option.partition("=")
        if not separator or not name or not path or name in paths:
            raise ValueError("Use a distinct NAME=PATH for each model.")
        paths[name] = Path(path)
    return paths


def freeze(paths: dict[str, Path]) -> None:
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    write_json(
        HERE / "frozen_models.json",
        {
            "revision": revision,
            "bundles": {
                name: sha256(path.read_bytes()).hexdigest() for name, path in paths.items()
            },
        },
    )


def prepare_runs(batch: str, source: Path) -> None:
    if not (HERE / "frozen_models.json").is_file():
        raise ValueError("Freeze the candidate models before preparing the gate.")
    authored = read_json(source)
    if set(authored) != set(VARIETIES):
        raise ValueError("Expected authored pairs in both languages.")
    prior, _, _ = corpus(ROOT, read_judgments=False)
    seen = {sentence_key(text) for _, text in prior}
    for path in (HERE / "runs").glob("*/*/manifest.json"):
        seen.update(sentence_key(item.sentence) for item in Run.load(path.parent).items)
    prepared = []
    for offset, (language, variety) in enumerate(VARIETIES.items()):
        rows = []
        for index, (positive, negative) in enumerate(authored[language], start=1):
            pair = f"{batch}-{language}-{index:02d}"
            for text, expected in ((positive, True), (negative, False)):
                key = sentence_key(text)
                if not key or key in seen:
                    raise ValueError(f"Repeated or empty test text: {text!r}")
                seen.add(key)
                rows.append((text, pair, expected))
        seed = 91701 + 2 * sum(batch.encode()) + offset
        Random(seed).shuffle(rows)
        items = []
        expectations = {}
        groups = {}
        for i, (text, pair, expected) in enumerate(rows, start=1):
            identifier = f"s{i:03d}"
            items.append(Item(identifier, text))
            expectations[identifier] = {"pair": pair, "expected": expected}
            groups[identifier] = pair
        run = prepare(
            items,
            backend="codex",
            language=language,
            variety=variety,
            seed=seed,
            repeats=REPEATS,
            batch_size=10,
            separate_groups=groups,
        )
        prepared.append((HERE / "runs" / batch / language, run, expectations))
    for directory, run, expectations in prepared:
        run.save(directory)
        write_json(directory / "expectations.json", expectations)


def publish() -> None:
    pairs = {}
    rejected = []
    sessions = set()
    manifests = sorted((HERE / "runs").glob("*/*/manifest.json"))
    for manifest in manifests:
        directory = manifest.parent
        run = Run.load(directory)
        if (run.model, run.effort, run.backend, run.repeats) != (
            DEFAULT_MODEL,
            "low",
            "codex",
            REPEATS,
        ):
            raise ValueError("Unexpected observation settings.")
        responses = load_responses(directory, run)
        if len(responses) != len(run.requests):
            raise ValueError(f"Incomplete responses in {directory}")
        judgments: dict[str, list[bool]] = {item.id: [] for item in run.items}
        for response in responses:
            if response.audit != "codex_events" or response.source_id in sessions:
                raise ValueError("Each response must come from a fresh, audited session.")
            sessions.add(response.source_id)
            for identifier, label in response.answers.items():
                judgments[identifier].append(label)
        expectations = read_json(directory / "expectations.json")
        for item in run.items:
            expected = expectations[item.id]
            votes = judgments[item.id]
            if len(votes) != REPEATS:
                raise ValueError(f"Missing replicate for {item.id}")
            row = {
                "language": run.language,
                "sentence": item.sentence,
                "label": expected["expected"],
                "votes": votes,
                "run": str(directory.relative_to(HERE)),
                "item_id": item.id,
            }
            pairs.setdefault(expected["pair"], []).append(row)

    selected = []
    sizes: Counter[str] = Counter()
    for pair, rows in sorted(pairs.items()):
        if len(rows) != 2 or {row["label"] for row in rows} != {False, True}:
            raise ValueError(f"Malformed pair: {pair}")
        language = rows[0]["language"]
        if not all(all(vote == row["label"] for vote in row["votes"]) for row in rows):
            rejected.append({"pair": pair, "items": rows})
            continue
        if sizes[language] < PAIRS_PER_LANGUAGE:
            sizes[language] += 1
            for row in rows:
                selected.append({"id": f"{language}-{len(selected) + 1:03d}", "pair": pair, **row})
    if any(sizes[language] != PAIRS_PER_LANGUAGE for language in VARIETIES):
        raise ValueError(f"Too few unanimously verified pairs: {dict(sizes)}")
    write_json(
        HERE / "test.json",
        {
            "model": DEFAULT_MODEL,
            "effort": "low",
            "repeats": REPEATS,
            "criterion": "Every item must match before any sentence-specific test correction.",
            "items": selected,
        },
    )
    write_json(
        HERE / "verification.json",
        {"sessions": len(sessions), "candidate_pairs": len(pairs), "rejected": rejected},
    )


def score(paths: dict[str, Path]) -> None:
    frozen = read_json(HERE / "frozen_models.json")["bundles"]
    if set(paths) != set(frozen):
        raise ValueError("Supply exactly the frozen model names.")
    items = read_json(HERE / "test.json")["items"]
    scores = {}
    for name, path in paths.items():
        archive = path.read_bytes()
        if sha256(archive).hexdigest() != frozen[name]:
            raise ValueError(f"Model changed after freezing: {name}")
        with ZipFile(BytesIO(archive)) as source:
            entries = json.loads(source.read(ENTRYPOINTS_FILE))
        examples: list[Example] = [
            ("text" if "text" in entries else item["language"], item["sentence"]) for item in items
        ]
        answers = predict(archive, examples)
        failures = [
            {"id": item["id"], "prediction": answer}
            for item, answer in zip(items, answers, strict=True)
            if answer != item["label"]
        ]
        failed = {entry["id"] for entry in failures}
        scores[name] = {
            "correct": len(items) - len(failures),
            "total": len(items),
            "passed": not failures,
            "by_language": {
                language: sum(
                    item["language"] == language and item["id"] not in failed for item in items
                )
                for language in VARIETIES
            },
            "by_label": {
                str(int(label)): sum(
                    item["label"] == label and item["id"] not in failed for item in items
                )
                for label in (False, True)
            },
            "failures": failures,
        }
    write_json(HERE / "scores.json", scores)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a held-out binary judgment gate.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("freeze", "score"):
        model_parser = commands.add_parser(command)
        model_parser.add_argument("models", nargs="+")
    prep = commands.add_parser("prepare")
    prep.add_argument("batch")
    prep.add_argument("source", type=Path)
    commands.add_parser("publish")
    args = parser.parse_args()
    if args.command == "freeze":
        freeze(model_paths(args.models))
    elif args.command == "prepare":
        prepare_runs(args.batch, args.source)
    elif args.command == "publish":
        publish()
    else:
        score(model_paths(args.models))


if __name__ == "__main__":
    main()
