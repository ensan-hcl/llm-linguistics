import argparse
from collections import defaultdict
from importlib import import_module, metadata
from pathlib import Path

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict
from workspace.exp_3 import lexicon

from .grammar import Grammar


def lexical_entries(
    sentences: list[str], grammar: Grammar
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    dictionary = import_module("sudachipy.dictionary")
    tokenizer = dictionary.Dictionary(dict="small").tokenizer()
    existing_verbs = {entry.lemma for entry in lexicon.verbs()}
    nominal: dict[str, set[str]] = defaultdict(set)
    other: dict[str, set[str]] = defaultdict(set)

    def add(target: dict[str, set[str]], category: str, form: str) -> None:
        if form and form not in grammar.lexicon.get(category, ()):
            target[category].add(form)

    for sentence in sentences:
        for token in tokenizer.tokenize(sentence):
            if token.is_oov():
                continue
            group, subtype, kind, _, conjugation, _ = token.part_of_speech()
            lemma = token.dictionary_form()
            if group == "名詞" and subtype == "数詞":
                add(nominal, "NUM", token.surface())
            elif group in ("名詞", "代名詞"):
                if lemma in lexicon.NOUNS or lemma in grammar.extra_nouns:
                    continue
                if kind == "地名":
                    categories = ("N", "N_PLACE", "N_LOC", "N_PATH")
                elif kind == "人名":
                    categories = ("N", "N_OTHER", "N_MOBILE", "N_HUMAN", "N_RECIPIENT")
                else:
                    categories = ("N", "N_OTHER", "N_MOBILE")
                for category in categories:
                    add(nominal, category, lemma)
            elif group == "形状詞":
                add(other, "NA", lemma)
            elif group in ("副詞", "連体詞"):
                add(other, "ADV" if group == "副詞" else "DET", lemma)
            elif group == "形容詞" and lemma.endswith("い"):
                for form, words in lexicon.adjective_forms(lemma).items():
                    for word in words:
                        add(other, f"A_{form}", word)
            elif group == "動詞" and lemma not in existing_verbs:
                if conjugation.startswith("五段"):
                    inflection = "godan"
                elif "一段" in conjugation:
                    inflection = "ichidan"
                elif conjugation.startswith("サ行変格") and lemma.endswith("する"):
                    inflection = "suru"
                else:
                    continue
                for form, words in lexicon.verb_forms(lexicon.inflect(lemma, inflection)).items():
                    for frame in ("I", "T"):
                        for word in words:
                            add(other, f"V{frame}_{form}", word)
    return dict(nominal), dict(other)


class DictionaryGrammar(Grammar):
    def __init__(self, entries: dict[str, set[str]]) -> None:
        self.entries = entries
        super().__init__()

    def _define_current(self) -> None:
        for category, words in self.entries.items():
            self.lexicon.setdefault(category, set()).update(words)
        super()._define_current()


def candidates(base: Grammar, sentences: list[str]) -> tuple[dict[str, Grammar], dict]:
    nominal, other = lexical_entries(sentences, base)
    extended: dict[str, set[str]] = defaultdict(set)
    for entries in (nominal, other):
        for key, words in entries.items():
            extended[key].update(words)
    models: dict[str, Grammar] = {
        "closed": base,
        "nominal": DictionaryGrammar(nominal),
        "morphology": DictionaryGrammar(dict(extended)),
    }
    details = {
        "dictionary": {name: metadata.version(name) for name in ("sudachipy", "sudachidict-small")},
        "added_entries": {
            name: sum(map(len, entries.values()))
            for name, entries in (("nominal", nominal), ("other", other))
        },
    }
    return models, details


def evaluate_coverage(directory: Path, output: Path) -> None:
    from .cycle import git

    run = Run.load(directory)
    models, details = candidates(Grammar(), [item.sentence for item in run.items])
    probabilities = predict(
        run.items,
        {
            name: lambda text, model=model: float(model.accepts(text))
            for name, model in models.items()
        },
    )
    report = evaluate(run, load_responses(directory, run), probabilities)
    for name, model in models.items():
        covered = [item for item in run.items if model.segmentable(item.sentence)]
        report["theories"][name]["segmentable"] = len(covered)
        report["theories"][name]["covered_disagreements"] = sum(
            report["items"][item.id]["grammaticality"] != probabilities[name][item.id]
            for item in covered
        )
    report["revision"] = git("rev-parse", "HEAD")
    report["run"] = directory.name
    report.update(details)
    write_json(output, report)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    evaluate_coverage(args.run, args.output)


if __name__ == "__main__":
    main()
