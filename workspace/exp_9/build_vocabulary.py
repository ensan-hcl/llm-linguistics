import argparse
import gzip
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Iterable
from importlib import import_module
from itertools import pairwise
from pathlib import Path

from llm_linguistics.data import Run, write_json

from .english.lexicon import inflect_plural, verb_forms
from .grammar import Grammar, english_tokens
from .japanese import inventory
from .japanese.morphology import GODAN
from .sample import PANEL_DIRECTORIES
from .vocabulary import DIRECTORY

HERE = Path(__file__).resolve().parent
UNIMORPH_VERB_FORMS = {
    "V;NFIN;IMP+SBJV": "base",
    "V;PRS;3;SG": "sg",
    "V;PST": "past",
    "V;V.PTCP;PST": "part",
    "V;V.PTCP;PRS": "ing",
}
WORDNET_ROLES = {
    "VI": {1, 2, 3, 4, 12, 13, 22, 23, 27},
    "VT": {8, 9, 10, 11, 15, 16, 17, 18, 19, 20, 21, 31},
    "DIT": {14},
    "VC": {26, 34},
    "VQ": {29},
    "SUBJECT_TO": {28, 35},
    "OBJECT_TO": {24},
    "OBJECT_BARE": {25},
    "GERUND": {33},
}
DETERMINERS = {
    "DET_pl": {"most", "several"},
    "DET_sg": {"another"},
}
ATTESTED_NAMES = [
    "alan",
    "allison",
    "brenda",
    "brian",
    "carl",
    "cheryl",
    "christina",
    "claire",
    "craig",
    "derek",
    "diane",
    "irene",
    "julia",
    "kirsten",
    "kristen",
    "liam",
    "marcus",
    "martha",
    "michelle",
    "patricia",
    "phillip",
    "richard",
    "rodney",
    "samantha",
    "steven",
    "wendy",
]
SECOND_PANEL_NAMES = [
    "alicia",
    "deanna",
    "emily",
    "heidi",
    "lori",
    "omar",
    "paula",
    "sharon",
    "sonia",
]
THIRD_PANEL_NAMES = [
    "deborah",
    "debra",
    "gina",
    "laura",
    "marla",
    "sara",
]
PREPOSITIONS = {
    "about",
    "above",
    "across",
    "against",
    "along",
    "among",
    "before",
    "below",
    "beyond",
    "despite",
    "down",
    "during",
    "for",
    "inside",
    "into",
    "off",
    "onto",
    "outside",
    "out",
    "over",
    "past",
    "since",
    "through",
    "throughout",
    "toward",
    "towards",
    "underneath",
    "until",
    "up",
    "upon",
    "within",
}


def panel_texts(language: str, directory: str) -> list[str]:
    return [item.sentence for item in Run.load(HERE / directory / language).items]


def index(path: Path) -> set[str]:
    with path.open(encoding="utf-8") as lines:
        return {line.split(maxsplit=1)[0] for line in lines if not line[0].isspace()}


def wordnet_frames(path: Path) -> dict[str, set[int]]:
    frames: dict[str, set[int]] = defaultdict(set)
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            if line[0].isspace():
                continue
            fields = line.split("|", 1)[0].split()
            word_count = int(fields[3], 16)
            lemmas = [word.lower() for word in fields[4 : 4 + 2 * word_count : 2]]
            pointer_start = 4 + 2 * word_count
            frame_start = pointer_start + 1 + 4 * int(fields[pointer_start])
            for offset in range(frame_start + 1, frame_start + 1 + 3 * int(fields[frame_start]), 3):
                frame = int(fields[offset + 1])
                word_number = int(fields[offset + 2], 16)
                for lemma in lemmas[word_number - 1 : word_number] if word_number else lemmas:
                    frames[lemma].add(frame)
    return dict(frames)


def wordnet_person_names(path: Path, *, include_full_names: bool) -> set[str]:
    names = set()
    name_pattern = re.compile(
        "[A-Z][a-z]+(?:_[A-Z][a-z]+)?" if include_full_names else "[A-Z][a-z]+"
    )
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            if line[0].isspace():
                continue
            fields = line.split("|", 1)[0].split()
            if fields[1] != "18":  # WordNet's noun.person lexicographer file
                continue
            end = 4 + 2 * int(fields[3], 16)
            pointer_count = int(fields[end])
            if "@i" in fields[end + 1 : end + 1 + 4 * pointer_count : 4]:
                names.update(word for word in fields[4:end:2] if name_pattern.fullmatch(word))
    return names


def english_entries(wordnet: Path, unimorph: Path, *, panel_count: int) -> dict:
    original = panel_texts("en", "rounds")
    added = [
        sentence
        for directory in PANEL_DIRECTORIES[1:panel_count]
        for sentence in panel_texts("en", directory)
    ]
    base = Grammar("en", "closed")
    words = {word for sentence in original + added for word in english_tokens(sentence)}
    unknown = {word for word in words if not base.segmentable(word)}

    nouns = index(wordnet / "index.noun")
    adjectives = index(wordnet / "index.adj")
    frames = wordnet_frames(wordnet / "data.verb")
    recorded_forms: dict[str, set[str]] = defaultdict(set)
    surfaces: dict[str, set[str]] = defaultdict(set)

    def add(category: str, word: str) -> None:
        if word not in unknown:
            return
        surfaces[category].add(word)
        if category in {"N_sg", "ADJ"}:
            vowel = word.startswith(("a", "e", "i", "o", "u")) and not word.startswith(
                ("one", "uni", "euro", "use")
            )
            onset = "vowel" if vowel or word in {"heir", "honest", "honor", "hour"} else "consonant"
            surfaces[f"{category}_{onset}"].add(word)

    with unimorph.open(encoding="utf-8") as lines:
        for line in lines:
            columns = line.rstrip("\n").split("\t")
            if len(columns) != 3:
                continue
            lemma, word, feature = (field.lower() for field in columns)
            slot = UNIMORPH_VERB_FORMS.get(feature.upper())
            if slot and lemma in frames:
                recorded_forms[lemma].add(slot)
            if word not in unknown:
                continue
            if feature in {"n;sg", "n;pl"} and lemma in nouns:
                add("N_sg" if feature == "n;sg" else "N_pl", word)
            elif feature in {"adj", "adj;cmpr"} and lemma in adjectives:
                add("ADJ" if feature == "adj" else "SYNTHETIC_COMPARATIVE", word)
            elif slot:
                for role, allowed in WORDNET_ROLES.items():
                    if allowed.intersection(frames.get(lemma, ())):
                        add(f"{role}_{slot}", word)

    for lemma, options in frames.items():
        if not re.fullmatch("[a-z]{2,}", lemma):
            continue
        # Generate regular forms only for slots missing from the source paradigm.
        for slot, word in verb_forms(lemma).items():
            if word in unknown and slot not in recorded_forms[lemma]:
                for role, allowed in WORDNET_ROLES.items():
                    if allowed & options:
                        add(f"{role}_{slot}", word)

    for word in unknown:
        if word in nouns:
            add("N_sg", word)
        if word in adjectives:
            add("ADJ", word)
        # WordNet indexes singular lemmas and a separate list of irregular plurals.
        singulars = {word.removesuffix("s"), word.removesuffix("es")}
        if word.endswith("ies"):
            singulars.add(word[:-3] + "y")
        if any(lemma in nouns and inflect_plural(lemma) == word for lemma in singulars):
            add("N_pl", word)
        if word in frames:
            for role, allowed in WORDNET_ROLES.items():
                if allowed & frames[word]:
                    add(f"{role}_base", word)

    with (wordnet / "noun.exc").open(encoding="utf-8") as exceptions:
        for row in exceptions:
            plural, *_ = row.split()
            add("N_pl", plural)
            if panel_count > 1:
                add("N_pl", "ex-" + plural)

    for category, members in DETERMINERS.items():
        for word in members:
            add(category, word)
    for preposition in PREPOSITIONS:
        add("PREP", preposition)
    add("N_pl", "women")
    for name in ATTESTED_NAMES:
        add("NAME", name)
    for sentence in original:
        # Ignore the sentence-initial capital when inferring proper-name status.
        for token in re.findall(r"[A-Za-z]+", sentence)[1:]:
            if token.istitle():
                add("NAME", token.lower())
    if panel_count > 1:
        for name in SECOND_PANEL_NAMES:
            add("NAME", name)
        if panel_count > 2:
            for name in THIRD_PANEL_NAMES:
                add("NAME", name)
        names = wordnet_person_names(wordnet / "data.noun", include_full_names=panel_count > 2)
        for sentence in original + added:
            tokens = re.findall(r"[A-Za-z]+", sentence)
            for token in tokens:
                if token in names and token.lower() + " " not in base.lexicon["NAME"]:
                    surfaces["NAME"].add(token.lower())
            for first, last in pairwise(tokens):
                if f"{first}_{last}" in names:
                    surfaces["NAME"].add(f"{first} {last}".lower())
        for sentence in added:
            tokens = re.findall(r"[A-Za-z]+", sentence)
            for i, token in enumerate(tokens[1:], start=1):
                neighbors = tokens[max(1, i - 1) : i] + tokens[i + 1 : i + 2]
                if (
                    token.istitle()
                    and token.lower() not in adjectives
                    and not any(word.istitle() for word in neighbors)
                ):
                    add("NAME", token.lower())
        for word in unknown:
            if word.startswith("ex-") and word.removeprefix("ex-") in nouns:
                add("N_sg", word)
            if word.endswith("men") and word[:-3] + "man" in nouns:
                add("N_pl", word)
        add("N_pl", "mentees")
    return {"surfaces": {category: sorted(forms) for category, forms in sorted(surfaces.items())}}


def jmdict_frames(path: Path, lemmas: set[str]) -> dict[str, set[str]]:
    mapping = {"transitive verb": "T", "intransitive verb": "I"}
    result: dict[str, set[str]] = defaultdict(set)
    with gzip.open(path, "rb") as stream:
        events = ET.iterparse(stream, events=("start", "end"))
        _, root = next(events)
        for event, entry in events:
            if event != "end" or entry.tag != "entry":
                continue
            known = {node.text for node in entry.findall("k_ele/keb") + entry.findall("r_ele/reb")}
            relevant = lemmas.intersection(known)
            if relevant:
                frames = {mapping[v.text] for v in entry.findall("sense/pos") if v.text in mapping}
                for lemma in relevant:
                    result[lemma].update(frames)
            root.clear()
    return dict(result)


def kind_for(lemma: str, paradigm: str) -> str | None:
    if paradigm.startswith("五段") and lemma[-1:] in GODAN:
        return "godan"
    if "一段" in paradigm and lemma.endswith("る"):
        return "ichidan"
    if paradigm.startswith("サ行変格") and lemma.endswith("する"):
        return "suru"
    if lemma in ("くる", "来る"):
        return "kuru"
    return None


def japanese_entries(jmdict: Path, *, panel_count: int) -> dict:
    dictionary = import_module("sudachipy.dictionary")
    tokenizer = dictionary.Dictionary(dict="small").tokenizer()
    base = Grammar("ja", "closed")
    surfaces: dict[str, set[str]] = defaultdict(set)
    verbs: set[tuple[str, str]] = set()
    adjectives: set[str] = set()
    known_verbs = {word for words in inventory.VERB_GROUPS.values() for word in words}
    known_adjectives = set(inventory.WORD_GROUPS["ADJ"]) | set(inventory.WORD_GROUPS["ADJ_STAT"])
    nominal_prefixes = {"お", "ご", "御"}
    nominal_suffixes = {"さん", "氏", "君", "様", "たち", "達", "ら"}
    if panel_count > 1:
        nominal_prefixes.update({"不", "非", "無", "未"})
        nominal_suffixes.update({"物", "長", "団", "省", "隊", "室"})
    if panel_count > 2:
        nominal_prefixes.update({"大", "新"})
        nominal_suffixes.update({"製", "院", "生"})

    def add(categories: Iterable[str], *words: str) -> None:
        for category in categories:
            surfaces[category].update(
                word for word in words if word and word not in base.lexicon.get(category, ())
            )

    sentences = [
        sentence
        for directory in PANEL_DIRECTORIES[:panel_count]
        for sentence in panel_texts("ja", directory)
    ]
    for sentence in sentences:
        tokens = tokenizer.tokenize(sentence)
        for i, token in enumerate(tokens):
            if token.is_oov():
                continue
            surface, lemma = token.surface(), token.dictionary_form()
            group, subtype, kind, _, paradigm, _ = token.part_of_speech()
            if group == "名詞" and subtype == "数詞":
                add(("NUM",), surface)
            elif group in {"名詞", "代名詞"}:
                if kind == "地名":
                    categories = ("N", "N_PLACE", "N_LOC", "N_PATH")
                elif kind == "人名":
                    categories = ("N", "N_MOBILE", "N_HUMAN", "N_RECIPIENT")
                else:
                    categories = ("N", "N_MOBILE")
                if lemma not in base.lexicon["N"]:
                    add(categories, lemma, surface)
                    if kind.startswith("サ変") and lemma + "する" not in known_verbs:
                        verbs.add((lemma + "する", "suru"))
                prefix = (
                    tokens[i - 1].surface()
                    if i and tokens[i - 1].part_of_speech()[0] == "接頭辞"
                    else ""
                )
                suffix = (
                    tokens[i + 1].surface()
                    if i + 1 < len(tokens) and tokens[i + 1].part_of_speech()[0] == "接尾辞"
                    else ""
                )
                if prefix not in nominal_prefixes:
                    prefix = ""
                if suffix not in nominal_suffixes:
                    suffix = ""
                if prefix or suffix:
                    add(categories, prefix + surface + suffix)
            elif group == "形状詞" and subtype != "助動詞語幹":
                add(("NA",), lemma)
            elif group in {"副詞", "連体詞"}:
                add(("ADV" if group == "副詞" else "DET",), lemma, surface)
            elif group == "形容詞" and lemma.endswith("い"):
                if lemma not in known_adjectives:
                    adjectives.add(lemma)
                if panel_count > 1 and i + 1 < len(tokens):
                    suffix = tokens[i + 1]
                    if suffix.part_of_speech()[0] == "接尾辞":
                        if suffix.dictionary_form() == "さ":
                            add(("N",), lemma[:-1] + "さ")
                        elif suffix.dictionary_form() == "がる":
                            verbs.add((lemma[:-1] + "がる", "godan"))
            elif group == "動詞":
                if panel_count > 1 and paradigm == "サ行変格" and lemma.endswith("ずる"):
                    lemma = lemma[:-2] + "じる"
                    paradigm = "上一段"
                elif panel_count > 1 and lemma == "いる" and paradigm.startswith("五段"):
                    verbs.add((lemma, "godan"))
                if lemma not in known_verbs and (inflection := kind_for(lemma, paradigm)):
                    verbs.add((lemma, inflection))
    lemmas = {word for word, _ in verbs}
    frames = jmdict_frames(jmdict, lemmas | {lemma.removesuffix("する") for lemma in lemmas})
    return {
        "surfaces": {
            category: sorted(words) for category, words in sorted(surfaces.items()) if words
        },
        "adjectives": sorted(adjectives),
        "verbs": [
            (
                word,
                kind,
                sorted(frames.get(word) or frames.get(word.removesuffix("する")) or {"I", "T"}),
            )
            for word, kind in sorted(verbs)
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Derive vocabulary from the exp9 sample texts.")
    parser.add_argument("wordnet_dict", type=Path)
    parser.add_argument("unimorph_english", type=Path)
    parser.add_argument("jmdict_gzip", type=Path)
    panels = parser.add_mutually_exclusive_group()
    panels.add_argument("--include-heldout", action="store_true")
    panels.add_argument("--include-third-panel", action="store_true")
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    args = parser.parse_args()
    panel_count = 3 if args.include_third_panel else 1 + int(args.include_heldout)
    english = english_entries(args.wordnet_dict, args.unimorph_english, panel_count=panel_count)
    japanese = japanese_entries(args.jmdict_gzip, panel_count=panel_count)
    write_json(args.output / "en.json", english)
    write_json(args.output / "ja.json", japanese)


if __name__ == "__main__":
    main()
