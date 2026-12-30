import argparse
import gzip
import json
import lzma
from collections import defaultdict
from pathlib import Path
from xml.etree.ElementTree import iterparse

from workspace.compare_mdl import ROOT, corpus

from .english import CONTROL, LINKING, TOKEN

HERE = Path(__file__).resolve().parent
FORMS = {
    "V;NFIN;IMP+SBJV": "BASE",
    "V;PRS;3;SG": "SG",
    "V;PST": "PAST",
    "V;V.PTCP;PST": "PART",
    "V;V.PTCP;PRS": "ING",
}
IRREGULAR = {
    "begin": ("began", "begun"),
    "break": ("broke", "broken"),
    "bring": ("brought", "brought"),
    "buy": ("bought", "bought"),
    "catch": ("caught", "caught"),
    "choose": ("chose", "chosen"),
    "come": ("came", "come"),
    "do": ("did", "done"),
    "drink": ("drank", "drunk"),
    "eat": ("ate", "eaten"),
    "fall": ("fell", "fallen"),
    "feel": ("felt", "felt"),
    "find": ("found", "found"),
    "forget": ("forgot", "forgotten"),
    "get": ("got", "got"),
    "give": ("gave", "given"),
    "go": ("went", "gone"),
    "have": ("had", "had"),
    "hear": ("heard", "heard"),
    "keep": ("kept", "kept"),
    "know": ("knew", "known"),
    "leave": ("left", "left"),
    "lose": ("lost", "lost"),
    "make": ("made", "made"),
    "meet": ("met", "met"),
    "put": ("put", "put"),
    "read": ("read", "read"),
    "run": ("ran", "run"),
    "say": ("said", "said"),
    "see": ("saw", "seen"),
    "send": ("sent", "sent"),
    "sit": ("sat", "sat"),
    "sleep": ("slept", "slept"),
    "speak": ("spoke", "spoken"),
    "stand": ("stood", "stood"),
    "swim": ("swam", "swum"),
    "take": ("took", "taken"),
    "teach": ("taught", "taught"),
    "tell": ("told", "told"),
    "think": ("thought", "thought"),
    "write": ("wrote", "written"),
}


def index(path: Path, *, tagged: bool = False) -> set[str]:
    words = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line[0].isspace():
                continue
            fields = line.split()
            head = fields[0]
            if head.replace("-", "").isalpha() and (
                not tagged or int(fields[-int(fields[2]) - 1]) > 0
            ):
                words.add(head)
    return words


def plural(word: str) -> str:
    if word.endswith(("s", "x", "z", "sh", "ch", "o")):
        return word + "es"
    if len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + "s"


def english(dictionary: Path, inflections: Path, *, compact: bool) -> dict[str, list[str]]:
    nouns = index(dictionary / "index.noun")
    verbs = index(dictionary / "index.verb")
    irregular_nouns: dict[str, set[str]] = defaultdict(set)
    known = set()
    if compact:
        examples, _, _ = corpus(ROOT, read_judgments=False, through=9)
        known = {
            token
            for language, sentence in examples
            if language == "en"
            for token in TOKEN.findall(sentence.lower())
        }
    frequent = {
        name: index(dictionary / name, tagged=True)
        for name in ("index.noun", "index.verb", "index.adj", "index.adv")
    }
    vocabulary = known.union(*frequent.values())
    for line in (dictionary / "noun.exc").read_text().splitlines():
        form, *lemmas = line.split()
        for lemma in lemmas:
            if lemma in nouns and form.isalpha():
                irregular_nouns[lemma].add(form)
    words: dict[str, set[str]] = defaultdict(set)
    for lemma in nouns:
        forms = irregular_nouns.get(lemma, {plural(lemma)})
        if compact and lemma not in vocabulary and not (forms & known):
            continue
        words[lemma].add("N_SG")
        for form in forms:
            words[form].add("N_PL")
    for label, name in (("ADJ", "index.adj"), ("ADVERB", "index.adv")):
        for lemma in index(dictionary / name):
            if not compact or lemma in vocabulary:
                words[lemma].add(label)

    recorded: dict[tuple[str, str], set[str]] = defaultdict(set)
    with inflections.open(encoding="utf-8") as stream:
        for line in stream:
            fields = line.rstrip("\n").split("\t")
            if len(fields) == 3:
                lemma, form, feature = fields
                if lemma in verbs and feature in FORMS and form.isalpha():
                    recorded[lemma, FORMS[feature]].add(form)
    for lemma in verbs:
        past = lemma + ("d" if lemma.endswith("e") else "ed")
        progressive = lemma.removesuffix("e") + "ing" if not lemma.endswith("ee") else lemma + "ing"
        paradigm = {
            "BASE": lemma,
            "SG": plural(lemma),
            "PAST": past,
            "PART": past,
            "ING": progressive,
        }
        forms = {
            slot: recorded.get((lemma, slot), {fallback}) for slot, fallback in paradigm.items()
        }
        if lemma in IRREGULAR:
            past_form, participle = IRREGULAR[lemma]
            forms["PAST"] = (
                forms["PAST"] | {past_form} if (lemma, "PAST") in recorded else {past_form}
            )
            forms["PART"] = (
                forms["PART"] | {participle} if (lemma, "PART") in recorded else {participle}
            )
        else:
            forms["PAST"] = forms["PAST"] | {past}
            forms["PART"] = forms["PART"] | {past}
        if (
            compact
            and lemma not in vocabulary
            and not any(values & known for values in forms.values())
        ):
            continue
        for slot, values in forms.items():
            for form in values:
                words[form].add(f"V_{slot}")
                if lemma in CONTROL:
                    words[form].add(f"CONTROL_{slot}")
                if lemma in LINKING:
                    words[form].add(f"LINK_{slot}")
    return {word: sorted(tags) for word, tags in sorted(words.items())}


def japanese(jmdict: Path) -> dict[str, list[str]]:
    adjectival_nouns = set()
    adjectives = set()
    with gzip.open(jmdict, "rb") as stream:
        _, root = next(events := iterparse(stream, events=("start", "end")))
        for event, entry in events:
            if event != "end" or entry.tag != "entry":
                continue
            parts = [node.text or "" for node in entry.findall("sense/pos")]
            forms = {
                node.text
                for node in entry.findall("k_ele/keb") + entry.findall("r_ele/reb")
                if node.text and len(node.text) >= 2
            }
            if any("keiyodoshi" in part for part in parts):
                adjectival_nouns.update(forms)
            if any("keiyoushi" in part for part in parts):
                adjectives.update(form for form in forms if form.endswith("い"))
            root.clear()
    return {"na": sorted(adjectival_nouns), "i": sorted(form[:-1] for form in adjectives)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the exp13 lexical data.")
    parser.add_argument("wordnet", type=Path)
    parser.add_argument("unimorph", type=Path)
    parser.add_argument("jmdict", type=Path)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    lexical_data = {
        "en": english(args.wordnet, args.unimorph, compact=args.compact),
        "ja": japanese(args.jmdict),
    }
    for language, data in lexical_data.items():
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
        (args.output / f"{language}.xz").write_bytes(lzma.compress(payload, preset=9))


if __name__ == "__main__":
    main()
