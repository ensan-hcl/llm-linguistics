import argparse
import gzip
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from hashlib import file_digest
from importlib import import_module, metadata
from itertools import product
from pathlib import Path

from llm_linguistics.collection import load_responses
from llm_linguistics.data import Run, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.theory import predict

from ..grammar import Grammar
from ..theory import lexicon
from .paradigms import InflectionParadigms

DERIVATION_MODES: tuple[tuple[str, lexicon.DesireProjection], ...] = (
    ("derived_verbs", "forms"),
    ("derived_voice", "none"),
    ("derived_factored", "stem"),
)


@dataclass(frozen=True)
class LexicalToken:
    surface: str
    lemma: str
    group: str
    subtype: str
    kind: str
    conjugation: str


def tokenize(sentences: Iterable[str]) -> Iterator[LexicalToken]:
    dictionary = import_module("sudachipy.dictionary")
    tokenizer = dictionary.Dictionary(dict="small").tokenizer()
    for sentence in sentences:
        for token in tokenizer.tokenize(sentence):
            if token.is_oov():
                continue
            group, subtype, kind, _, conjugation, _ = token.part_of_speech()
            yield LexicalToken(
                token.surface(), token.dictionary_form(), group, subtype, kind, conjugation
            )


def jmdict_valency(path: Path) -> dict[str, set[str]]:
    roles = {"transitive verb": "T", "intransitive verb": "I"}
    result: dict[str, set[str]] = defaultdict(set)
    with gzip.open(path, "rb") as archive:
        events = ET.iterparse(archive, events=("start", "end"))
        _, root = next(events)
        for event, entry in events:
            if event != "end" or entry.tag != "entry":
                continue
            frames = {roles[tag.text] for tag in entry.findall("sense/pos") if tag.text in roles}
            if frames:
                for form in (*entry.findall("k_ele/keb"), *entry.findall("r_ele/reb")):
                    if form.text:
                        result[form.text].update(frames)
            root.clear()
    return dict(result)


def lexical_entries(
    tokens: Iterable[LexicalToken],
    grammar: Grammar,
    valency: Mapping[str, set[str]] | None = None,
    applied: dict[str, list[str]] | None = None,
    *,
    derive_verbs: bool = False,
    desire: lexicon.DesireProjection = "forms",
    paradigms: InflectionParadigms | None = None,
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    existing_verbs = {entry.lemma for entry in lexicon.verbs()}
    valency = valency if valency is not None else {}
    nominal: dict[str, set[str]] = defaultdict(set)
    other: dict[str, set[str]] = defaultdict(set)
    generated_verbs: set[tuple[str, str]] = set()

    def add(target: dict[str, set[str]], category: str, form: str) -> None:
        if form and form not in grammar.lexicon.get(category, ()):
            target[category].add(form)

    def add_verb(lemma: str, inflection: str) -> None:
        if lemma in existing_verbs or (lemma, inflection) in generated_verbs:
            return
        generated_verbs.add((lemma, inflection))
        known_frames = valency.get(lemma) or valency.get(lemma.removesuffix("する"))
        if known_frames and applied is not None:
            applied[lemma] = sorted(known_frames)
        frames = known_frames or {"I", "T"}
        inflected = lexicon.inflect(lemma, inflection)
        for frame in frames:
            projections = (
                lexicon.verb_projections(frame, inflected, desire=desire)
                if derive_verbs
                else [(f"V{frame}", lexicon.verb_forms(inflected))]
            )
            for prefix, forms in projections:
                if (
                    paradigms is not None
                    and prefix.startswith("V")
                    and paradigms.add(prefix.removeprefix("V"), forms)
                ):
                    continue
                for form, words in forms.items():
                    for word in words:
                        add(other, f"{prefix}_{form}", word)

    for token in tokens:
        lemma, group, kind = token.lemma, token.group, token.kind
        if group == "名詞" and token.subtype == "数詞":
            add(nominal, "NUM", token.surface)
        elif group in ("名詞", "代名詞"):
            if kind.startswith("サ変"):
                add_verb(lemma + "する", "suru")
            if lemma in lexicon.NOUNS or lemma in grammar.extra_nouns:
                continue
            if kind == "地名":
                categories = ("N", "N_PLACE", "N_LOC", "N_PATH")
            elif kind == "人名":
                categories = ("N", "N_MOBILE", "N_HUMAN", "N_RECIPIENT")
            else:
                categories = ("N", "N_MOBILE")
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
            if token.conjugation.startswith("五段") and lemma[-1:] in lexicon.base.GODAN:
                inflection = "godan"
            elif "一段" in token.conjugation:
                inflection = "ichidan"
            elif token.conjugation.startswith("サ行変格") and lemma.endswith("する"):
                inflection = "suru"
            else:
                continue
            add_verb(lemma, inflection)
    return dict(nominal), dict(other)


class DictionaryGrammar(Grammar):
    def __init__(
        self,
        entries: dict[str, set[str]],
        *,
        semantic_cases: bool = True,
        paradigms: InflectionParadigms | None = None,
    ) -> None:
        self.entries = entries
        self.paradigms = paradigms
        super().__init__(semantic_cases=semantic_cases)

    def _word_surfaces(self) -> set[str]:
        word_parts = {
            rhs
            for alternatives in self.rules.values()
            for rhs in alternatives
            if rhs and rhs[0].startswith(("@PARADIGM_STEM_", "@DESIRE_"))
        }
        internal = {
            symbol[1:] for parts in word_parts for symbol in parts if symbol.startswith("@")
        }
        words = {
            word
            for category, forms in self.lexicon.items()
            if category not in internal
            for word in forms
        }
        for parts in word_parts:
            surfaces = (
                self.lexicon[symbol[1:]] if symbol.startswith("@") else (symbol,)
                for symbol in parts
            )
            words.update("".join(form) for form in product(*surfaces))
        return words

    def _define_current(self) -> None:
        for category, words in self.entries.items():
            self.lexicon.setdefault(category, set()).update(words)
        super()._define_current()
        if self.paradigms is not None:
            self.paradigms.install(self)
        stems = {
            name.removeprefix("DESIRE_").removesuffix("_stem_pos"): name
            for name in self.entries
            if name.startswith("DESIRE_") and name.endswith("_stem_pos")
        }
        if stems:
            for form, suffixes in lexicon.adjective_forms("たい").items():
                suffix = f"DESIRE_SUFFIX_{form}"
                for frame, stem in stems.items():
                    verb = f"VERB_{frame}_{form}"
                    if verb in self.rules:
                        self.lexicon[suffix] = suffixes
                        self.add(verb, f"@{stem}", f"@{suffix}")


def candidates(
    base: Grammar,
    sentences: list[str],
    valency_path: Path | None = None,
    *,
    derive_verbs: bool = False,
) -> tuple[dict[str, Grammar], dict]:
    tokens = list(dict.fromkeys(tokenize(sentences)))
    nominal, other = lexical_entries(tokens, base)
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
    valency = jmdict_valency(valency_path) if valency_path is not None else None
    if valency_path is not None:
        applied: dict[str, list[str]] = {}
        restricted_nominal, restricted_other = lexical_entries(tokens, base, valency, applied)
        models["valency"] = DictionaryGrammar(restricted_nominal | restricted_other)
        with valency_path.open("rb") as handle:
            details["jmdict_sha256"] = file_digest(handle, "sha256").hexdigest()
        details["jmdict_applied_valency"] = dict(sorted(applied.items()))
        details["jmdict_source"] = {
            "download": "https://www.edrdg.org/pub/Nihongo/JMdict_e.gz",
            "attribution": "Electronic Dictionary Research and Development Group, JMdict",
            "licence": "https://www.edrdg.org/edrdg/licence.html",
        }
        details["added_entries"]["valency_other"] = sum(map(len, restricted_other.values()))
    if derive_verbs:
        for name, desire in DERIVATION_MODES:
            derived_nominal, derived_other = lexical_entries(
                tokens, base, valency, derive_verbs=True, desire=desire
            )
            models[name] = DictionaryGrammar(derived_nominal | derived_other)
            details["added_entries"][f"{name}_other"] = sum(map(len, derived_other.values()))
        paradigms = InflectionParadigms()
        derived_nominal, derived_other = lexical_entries(
            tokens, base, valency, derive_verbs=True, paradigms=paradigms
        )
        models["derived_paradigms"] = DictionaryGrammar(
            derived_nominal | derived_other, paradigms=paradigms
        )
        stored = paradigms.size() + sum(map(len, derived_other.values()))
        details["added_entries"]["derived_paradigms_other"] = stored
    return models, details


def evaluate_coverage(
    directory: Path,
    output: Path,
    valency_path: Path | None = None,
    *,
    derive_verbs: bool = False,
) -> None:
    from ..cycle import git

    revision = git("rev-parse", "HEAD")
    run = Run.load(directory)
    models, details = candidates(
        Grammar(), [item.sentence for item in run.items], valency_path, derive_verbs=derive_verbs
    )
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
    report["revision"] = revision
    report["run"] = directory.name
    report.update(details)
    write_json(output, report)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--valency", type=Path)
    parser.add_argument("--derive-verbs", action="store_true")
    args = parser.parse_args()
    evaluate_coverage(args.run, args.output, args.valency, derive_verbs=args.derive_verbs)


if __name__ == "__main__":
    main()
