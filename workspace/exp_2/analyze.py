import argparse
from pathlib import Path


from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict

from .grammar import Grammar
from .morphology import I_ADJECTIVES, NA_ADJECTIVES, NOUNS, VERBS

ROOT = Path(__file__).parent


def freeze_predictions(run: Run, output: Path) -> tuple[dict, dict]:
    grammar = Grammar()
    grammar_syntax = Grammar(case=False, polarity=False)
    grammar_case = Grammar(polarity=False)
    predictions = predict(
        run.items,
        {
            "uninformative": lambda _: 0.5,
            "lexical_coverage": lambda sentence: float(grammar.segmentable(sentence)),
            "phrase_structure": lambda sentence: float(grammar_syntax.accepts(sentence)),
            "case": lambda sentence: float(grammar_case.accepts(sentence)),
            "case_and_polarity": lambda sentence: float(grammar.accepts(sentence)),
        },
    )
    predictions["uniform_deviation_1pct"] = {
        item_id: 0.99 if prediction else 0.01
        for item_id, prediction in predictions["case_and_polarity"].items()
    }
    grammar_size = {
        "productions": sum(map(len, grammar.rules.values())),
        "lexical_categories": len(grammar.lexicon),
        "generated_surface_entries": sum(map(len, grammar.lexicon.values())),
        "noun_lemmas": len(NOUNS),
        "verb_lemmas": sum(map(len, VERBS.values())),
        "adjective_lemmas": len(I_ADJECTIVES) + len(NA_ADJECTIVES),
    }
    write_json(output / "predictions.json", predictions)
    write_json(output / "grammar_size.json", grammar_size)
    return predictions, grammar_size


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=ROOT / "runs" / "terra_200")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--predict-only", action="store_true")
    args = parser.parse_args()
    output = args.output or args.run
    run = Run.load(args.run)

    if (output / "predictions.json").exists():
        predictions = read_json(output / "predictions.json")
        grammar_size = read_json(output / "grammar_size.json")
    else:
        predictions, grammar_size = freeze_predictions(run, output)
    if args.predict_only:
        return

    responses = load_responses(args.run, run)
    report = evaluate(run, responses, predictions)
    answers = {key: value for response in responses for key, value in response.answers.items()}
    labels = read_json(args.run / "design_labels.json")
    report["design_agreement"] = sum(
        value == labels[key]["intended"] for key, value in answers.items()
    ) / len(answers)
    report["grammar_size"] = grammar_size
    report["confusion"] = {
        theory: {
            label: sum((answers[key], values[key] >= 0.5) == pair for key in answers)
            for label, pair in {
                "true_positive": (True, True),
                "true_negative": (False, False),
                "false_positive": (False, True),
                "false_negative": (True, False),
            }.items()
        }
        for theory, values in predictions.items()
    }
    report["errors"] = {
        theory: [
            {
                "id": item.id,
                "sentence": item.sentence,
                "condition": item.condition,
                "terra": answers[item.id],
                "prediction": values[item.id],
            }
            for item in run.items
            if (values[item.id] >= 0.5) != answers[item.id]
        ]
        for theory, values in predictions.items()
    }
    write_json(output / "report.json", report)
    for name, metrics in report["theories"].items():
        print(f"{name}: {metrics['accuracy']:.1%}")
    print("Full grammar errors:", report["errors"]["case_and_polarity"])


if __name__ == "__main__":
    main()
