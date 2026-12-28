import argparse
import json
import subprocess
import sys
from pathlib import Path

from llm_linguistics.collection import load_responses, pending
from llm_linguistics.data import Run, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.redteam import freeze_challenge, load_proposals, score_challenge
from llm_linguistics.theory import predict
from workspace.exp_2.grammar import Grammar as Baseline

ROOT = Path(__file__).parent
WORKSPACE = ROOT.parent


def get_grammar(name: str) -> Baseline:
    if name == "baseline":
        return Baseline()
    if name in ("current", "structural"):
        from .grammar import Grammar

        return Grammar(semantic_cases=name == "current")
    raise ValueError(f"Unknown theory: {name}")


def revision() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def histories() -> list[Path]:
    return [
        WORKSPACE / "exp_2" / "runs" / "terra_200",
        WORKSPACE / "exp_2" / "runs" / "terra_transfer_40",
        *sorted((ROOT / "rounds").glob("*/manifest.json")),
    ]


def run_paths() -> list[Path]:
    return [path.parent if path.name == "manifest.json" else path for path in histories()]


def prepare(args: argparse.Namespace) -> None:
    directory = ROOT / "rounds" / args.round
    if directory.exists():
        raise ValueError(f"Round already exists: {directory}")
    dirty = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--",
            "src/llm_linguistics",
            "workspace/exp_2/grammar.py",
            "workspace/exp_2/morphology.py",
            "workspace/exp_3/grammar.py",
            "workspace/exp_3/lexicon.py",
            "workspace/exp_3/cycle.py",
        ],
        cwd=ROOT.parents[1],
        text=True,
    )
    if dirty:
        raise ValueError("Commit the executable theory and cycle code before freezing.")
    paths = sorted((ROOT / "proposals" / args.round).glob("*.json"))
    grammar = get_grammar(args.theory)
    previous = [
        item.sentence for path in run_paths() if path != directory for item in Run.load(path).items
    ]
    theories = {args.theory: lambda sentence: float(grammar.accepts(sentence))}
    if args.theory != "baseline":
        baseline = Baseline()
        theories["baseline"] = lambda sentence: float(baseline.accepts(sentence))
    if args.theory == "current":
        structural = get_grammar("structural")
        theories["structural"] = lambda sentence: float(structural.accepts(sentence))
    run = freeze_challenge(
        directory,
        load_proposals(paths),
        theories,
        active=args.theory,
        revision=revision(),
        coverage=grammar.segmentable,
        normalize=grammar.normalize,
        previous=previous,
        seed=args.seed,
        batch_size=args.batch_size,
    )
    print(f"{len(run.items)} items / {len(run.requests)} requests; {directory}")


def size_proxies(grammar: Baseline) -> dict[str, int]:
    # Expanded grammar size is a diagnostic, not a formal minimality measure.
    return {
        "productions": sum(map(len, grammar.rules.values())),
        "nonterminals": len(grammar.rules),
        "lexical_categories": len(grammar.lexicon),
        "distinct_surface_forms": len(set().union(*grammar.lexicon.values())),
    }


def regressions(args: argparse.Namespace, *, theory_revision: str | None = None) -> None:
    current = get_grammar(args.theory)
    baseline = Baseline()
    result = {
        "theory_revision": theory_revision or revision(),
        "size_proxies": {
            name: size_proxies(grammar)
            for name, grammar in {"baseline": baseline, args.theory: current}.items()
        },
        "runs": {},
    }
    for path in run_paths():
        run = Run.load(path)
        if pending(path, run):
            continue
        predictions = predict(
            run.items,
            {
                "baseline": lambda sentence: float(baseline.accepts(sentence)),
                args.theory: lambda sentence: float(current.accepts(sentence)),
            },
        )
        responses = load_responses(path, run)
        report = evaluate(run, responses, predictions)
        observed = {key: value for response in responses for key, value in response.answers.items()}
        report["errors"] = [
            {
                "sentence": item.sentence,
                "condition": item.condition,
                "observed": observed[item.id],
                "prediction": predictions[args.theory][item.id],
                "surface_coverage": current.segmentable(item.sentence),
            }
            for item in run.items
            if (predictions[args.theory][item.id] >= 0.5) != observed[item.id]
        ]
        result["runs"][path.name] = report
        print(path.name, {key: value["accuracy"] for key, value in report["theories"].items()})
    write_json(args.output, result)


def vocabulary_markdown(theory_revision: str | None = None) -> str:
    from collections import defaultdict

    from .lexicon import vocabulary

    labels = {
        "nouns": "名詞",
        "i_adjectives": "イ形容詞",
        "stative_i_adjectives": "主格対象を取るイ形容詞",
        "na_adjectives": "ナ形容詞",
        "stative_na_adjectives": "主格対象を取るナ形容詞",
        "determiners": "連体詞",
        "adverbs": "副詞",
        "negative_adverbs": "否定極性表現",
        "scalar_adverbs": "程度副詞",
        "interrogatives": "疑問詞",
        "numerals": "数",
        "counters": "助数詞",
        "particles": "格・焦点助詞",
        "auxiliaries": "補助動詞",
        "compound_verbs": "複合動詞後項",
        "stem_adjectives": "動詞語幹に付く形容詞",
    }
    data = vocabulary()
    grammar = get_grammar("current")
    lines = [
        "# 利用可能な語彙（Exp. 3）",
        "",
        f"理論コミット: `{theory_revision or revision()}`",
        "",
        "語彙辞書から自動生成。見出し語の列挙であり、活用形・派生形は実装で生成される。",
        "語彙の分節が可能であっても、文法性は構文制約によって判定される。",
        "",
        "## 動詞（活用型・基本格フレーム別）",
    ]
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for entry in data["verbs"]:
        groups[(entry["conjugation"], entry["frame"])].append(entry["lemma"])
    for (kind, frame), words in sorted(groups.items()):
        lines.extend(["", f"**{kind} / {frame} ({len(words)})**", "", "、".join(words)])
    lines.extend(["", "### 格フレームの凡例", ""])
    for frame, description in data.get("verb_frames", {}).items():
        lines.append(f"- {frame}: {description}")
    for key, label in labels.items():
        words = data[key]
        lines.extend(["", f"## {label}（{len(words)}）", "", "、".join(words)])
    lines.extend(["", "## 名詞の意味分類", ""])
    for category, words in data.get("noun_classes", {}).items():
        lines.extend([f"**{category}**", "", "、".join(words), ""])
    lines.extend(
        [
            "## 生産的な活用・派生",
            "",
            "非過去・過去、否定、丁寧形、テ形、条件形、命令・禁止、受身、可能、使役、使役受身、願望。",
            "語形の完全な一覧は `cycle vocabulary --format surfaces` で取得できる。",
        ]
    )
    terminals = sorted(
        {
            token
            for rules in grammar.rules.values()
            for rule in rules
            for token in rule
            if token not in grammar.rules and not token.startswith("@")
        }
    )
    lines.extend(["", "## 構文の固定文字列", "", "、".join(terminals)])
    return "\n".join(lines)


def main() -> None:
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest="command", required=True)
    pre = commands.add_parser("prepare")
    pre.add_argument("round")
    pre.add_argument("--theory", default="current", choices=["baseline", "current"])
    pre.add_argument("--seed", type=int, required=True)
    pre.add_argument("--batch-size", type=int, default=20)
    score = commands.add_parser("score")
    score.add_argument("round")
    regress = commands.add_parser("regression")
    regress.add_argument("output", type=Path)
    regress.add_argument(
        "--theory", default="current", choices=["baseline", "structural", "current"]
    )
    judge = commands.add_parser("judge")
    judge.add_argument("sentences", nargs="*")
    judge.add_argument("--theory", default="current", choices=["baseline", "structural", "current"])
    commands.add_parser("snapshot")
    commands.add_parser("stats")
    vocab = commands.add_parser("vocabulary")
    vocab.add_argument("--format", choices=["json", "markdown", "surfaces"], default="json")
    args = cli.parse_args()
    if args.command == "prepare":
        prepare(args)
    elif args.command == "score":
        report = score_challenge(ROOT / "rounds" / args.round)
        print(json.dumps(report["challenge"], ensure_ascii=False, indent=2))
    elif args.command == "regression":
        regressions(args)
    elif args.command == "judge":
        grammar = get_grammar(args.theory)
        for sentence in args.sentences or sys.stdin:
            sentence = sentence.strip()
            if not sentence:
                continue
            print(
                json.dumps(
                    {
                        "sentence": sentence,
                        "grammatical": grammar.accepts(sentence),
                        "surface_coverage": grammar.segmentable(sentence),
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )
    elif args.command == "stats":
        print(
            json.dumps(
                {
                    name: size_proxies(get_grammar(name))
                    for name in ("baseline", "structural", "current")
                },
                indent=2,
            )
        )
    elif args.command == "snapshot":
        theory_revision = revision()
        directory = ROOT / "evaluations" / theory_revision[:12]
        directory.mkdir(parents=True, exist_ok=False)
        regressions(
            argparse.Namespace(theory="current", output=directory / "regression.json"),
            theory_revision=theory_revision,
        )
        (directory / "vocabulary.md").write_text(
            vocabulary_markdown(theory_revision) + "\n", encoding="utf-8"
        )
        print(directory)
    elif args.command == "vocabulary":
        from .lexicon import vocabulary

        if args.format == "markdown":
            print(vocabulary_markdown())
        elif args.format == "surfaces":
            print(
                json.dumps(
                    {key: sorted(values) for key, values in get_grammar("current").lexicon.items()},
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(json.dumps(vocabulary(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
