import argparse
from pathlib import Path

from grammar import Grammar

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, read_json, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict

ROOT = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=ROOT / "runs" / "terra_200")
    args = parser.parse_args()
    run = Run.load(args.run)
    responses = load_responses(args.run, run)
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
    report = evaluate(run, responses, predictions)
    answers = {key: value for response in responses for key, value in response.answers.items()}
    labels = read_json(args.run / "design_labels.json")
    report["design_agreement"] = sum(
        value == labels[key]["intended"] for key, value in answers.items()
    ) / len(answers)
    report["grammar_size"] = {
        "productions": sum(map(len, grammar.rules.values())),
        "lexical_categories": len(grammar.lexicon),
        "generated_surface_entries": sum(map(len, grammar.lexicon.values())),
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
    write_json(args.run / "predictions.json", predictions)
    write_json(args.run / "report.json", report)
    for name, metrics in report["theories"].items():
        print(f"{name}: {metrics['accuracy']:.1%}")
    print("Full grammar errors:", report["errors"]["case_and_polarity"])


if __name__ == "__main__":
    main()
