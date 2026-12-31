import argparse
import json
from dataclasses import asdict
from pathlib import Path

from llm_linguistics.chart import derive

from .evaluation.compare import compare
from .model import Grammar
from .model.japanese_projection import japanese_derivation
from .model.movement import CHAINS, linked_occurrences
from .model.text import is_japanese


def inspect(text: str) -> dict:
    grammar = Grammar()
    if is_japanese(text):
        tree = japanese_derivation(text)
    else:
        chart = grammar.english.chart_input(text)
        tree = None
        if chart is not None:
            surface, tokens, lexicon = chart
            rules, root = grammar.english.syntax_for(
                tokens, interrogative=text.rstrip().endswith("?")
            )
            tree = derive(surface, rules, lexicon, root)
    return {
        "text": text,
        "structural": grammar.parse(text),
        "derivation": asdict(tree) if tree else None,
        "chains": linked_occurrences(tree) if tree else [],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the bilingual projection grammar.")
    commands = parser.add_subparsers(dest="command", required=True)
    comparison = commands.add_parser("compare")
    comparison.add_argument("--fit", action="store_true")
    comparison.add_argument("--archive", type=Path)
    inspector = commands.add_parser("inspect")
    inspector.add_argument("text")
    generator = commands.add_parser("spellout")
    generator.add_argument("chain", choices=CHAINS)
    generator.add_argument("frame", help="Use {upper} and {lower} for the two copies.")
    generator.add_argument("material")
    args = parser.parse_args()
    if args.command == "compare":
        result = compare(fit=args.fit, output=args.archive)
    elif args.command == "spellout":
        chain = CHAINS[args.chain]
        result = inspect(chain.spell_out(args.frame, args.material))
        result["licensed_chain"] = result["structural"] and any(
            link["chain"] == chain.name for link in result["chains"]
        )
    else:
        result = inspect(args.text)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
