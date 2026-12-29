import argparse
from pathlib import Path
from time import perf_counter

from llm_linguistics.cfg import Quotient, quotient
from llm_linguistics.chart import first_characters
from llm_linguistics.collection import pending
from llm_linguistics.data import Run, write_json
from workspace.exp_3.cycle import size_proxies

from ..cycle import REPO, git, run_paths
from ..grammar import Grammar


def simplify(grammar: Grammar) -> Quotient:
    result = quotient(grammar.rules, grammar.lexicon)
    grammar.rules = result.rules
    grammar.lexicon = {name: set(words) for name, words in result.lexicon.items()}
    grammar.first = first_characters(grammar.rules, grammar.lexicon)
    grammar.index_surfaces()
    return result


def verify(output: Path, through: str) -> None:
    unmodified = Grammar()
    minimized = Grammar()
    structure = simplify(minimized)
    result = {
        "revision": git("rev-parse", "HEAD"),
        "source": size_proxies(unmodified),
        "quotient": size_proxies(minimized),
        "aliases": structure.aliases,
        "unproductive": structure.dead,
        "unreachable": structure.unreachable,
        "verification": {},
    }
    for path in run_paths():
        if path.parent.name == "rounds" and path.name > through:
            continue
        run = Run.load(path)
        if pending(path, run):
            continue
        start = perf_counter()
        original = [unmodified.accepts(item.sentence) for item in run.items]
        middle = perf_counter()
        compressed = [minimized.accepts(item.sentence) for item in run.items]
        end = perf_counter()
        differences = [
            item.id
            for item, before, after in zip(run.items, original, compressed, strict=True)
            if before != after
        ]
        label = path.relative_to(REPO).as_posix()
        result["verification"][label] = {
            "items": len(run.items),
            "differences": differences,
            "unmodified_seconds": round(middle - start, 3),
            "quotient_seconds": round(end - middle, 3),
        }
        print(label, len(run.items), len(differences), flush=True)
    write_json(output, result)


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--through", default="round_012")
    args = cli.parse_args()
    verify(args.output, args.through)


if __name__ == "__main__":
    main()
