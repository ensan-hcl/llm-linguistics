import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from .compression import encode_groups, english_groups, member_bytes
from .cycle import HERE, initial_counts, training_digest
from .seed.english import MASS, closed_classes
from .seed.grammar import JAPANESE
from .seed.japanese import NA_ENDING
from .seed.revised import DERIVE, LABELS
from .seed.storage import read_english, read_groups

PRODUCTIVE_NA = {"的", "げ", "風", "性", "調", "やか", "そう"}
CORE_NA = set(
    [
        "静か",
        "穏やか",
        "健やか",
        "鮮やか",
        "軽やか",
        "緩やか",
        "和やか",
        "豊か",
        "確か",
        "明らか",
        "平らか",
        "明瞭",
        "丁寧",
        "複雑",
        "清潔",
        "幸せ",
        "元気",
        "人気",
        "有名",
        "便利",
        "不便",
        "安全",
        "真面目",
        "真剣",
        "熱心",
        "大事",
        "大切",
        "心配",
        "結構",
        "立派",
        "簡単",
        "馬鹿",
        "上手",
        "下手",
        "苦手",
        "好き",
        "嫌い",
        "大好き",
        "大嫌い",
        "きれい",
        "綺麗",
        "すてき",
        "素敵",
        "おだやか",
        "しずか",
        "しなやか",
        "にぎやか",
        "賑やか",
        "柔らか",
        "なめらか",
        "滑らか",
        "不思議",
        "特別",
        "親切",
        "変",
        "丈夫",
        "強烈",
        "積極的",
        "消極的",
    ]
)
CLOSED_WITH_OPEN = {"have", "has", "had", "do", "does", "did", "like"}
PARADIGM_FAMILIES = ("ed", "ing", "s")


def default_tags(word: str) -> set[str]:
    if word in MASS:
        return {"N_MASS"}
    labels = {"N_PL" if word.endswith("s") else "N_SG"}
    if word.endswith("ly"):
        labels.add("ADVERB")
    elif word.endswith(("ous", "ful", "less", "able", "ive", "ic")):
        labels.add("ADJ")
    return labels


def default_dictionary(original: dict[str, list[str]]) -> dict[str, list[str]]:
    closed = closed_classes()
    return {
        word: tags
        for word, tags in original.items()
        if set(tags) != default_tags(word) and (word not in closed or word in CLOSED_WITH_OPEN)
    }


def paradigm_dictionary(defaults: dict[str, list[str]]) -> dict[str, list[str]]:
    generated: dict[str, set[str]] = {}
    for word, tags in defaults.items():
        if "V_BASE" in tags:
            for family in PARADIGM_FAMILIES:
                generated.setdefault(DERIVE[family](word), set()).update(LABELS[family])
    compact = {}
    for word, tags in defaults.items():
        irregular = set(tags) - generated.get(word, set())
        if irregular:
            compact[word] = sorted(irregular)
    return compact


def pack_en(lexicon: dict[str, list[str]]) -> bytes:
    candidates = []
    for families in (0, 9, 15):
        for derivations in (0, 112):
            groups, metadata, words = english_groups(
                lexicon, families, layout="ordered", blocking="none", derivations=derivations
            )
            candidates.append(encode_groups(groups, metadata, thorough=False, word_ids=words))
    return min(candidates, key=member_bytes)


def active_stems(texts: list[str], na: set[str], i: set[str]) -> set[str]:
    eligible = na - i
    maximum = max(map(len, eligible), default=0)
    return {
        text[ending.start() - length : ending.start()]
        for sentence in texts
        if JAPANESE.search(sentence)
        if (text := "".join(sentence.split()).rstrip("。！？?!」"))
        if (ending := NA_ENDING.search(text))
        for length in range(2, min(ending.start(), maximum) + 1)
        if text[ending.start() - length : ending.start()] in eligible
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Encode the broad lexical and inflection designs.")
    parser.add_argument("--output", type=Path, default=HERE / "resources")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    counts, _ = initial_counts()
    lexicon = read_english(HERE / "seed" / "en.bin")
    defaults = default_dictionary(lexicon)
    paradigms = paradigm_dictionary(defaults)
    (na, i), _ = read_groups(HERE / "seed" / "ja.bin")
    # Each productive class is a suffix, and longer listed stems still override it.
    japanese = PRODUCTIVE_NA | CORE_NA
    observed = japanese | active_stems(list(counts), set(na), set(i))
    members = {}
    for mode, english in (("defaults", defaults), ("paradigms", paradigms)):
        path = args.output / f"en_{mode}.bin"
        payload = pack_en(english)
        path.write_bytes(payload)
        if read_english(path) != {word: sorted(tags) for word, tags in english.items()}:
            raise ValueError(f"English resource failed to round-trip: {path}.")
        counts_by_tag = Counter(tag for tags in english.values() for tag in tags)
        members[path.name] = {
            "entries": len(english),
            "tag_counts": dict(counts_by_tag),
            "deflated_bytes": member_bytes(payload),
            "sha256": sha256(payload).hexdigest(),
        }
    for mode, stems in (("productive", japanese), ("active", observed)):
        path = args.output / f"ja_{mode}.bin"
        payload = encode_groups([sorted(stems), i], {}, thorough=True)
        path.write_bytes(payload)
        groups, _ = read_groups(path)
        if (set(groups[0]), set(groups[1])) != (stems, set(i)):
            raise ValueError(f"Japanese resource failed to round-trip: {path}.")
        members[path.name] = {
            "na_stems": len(stems),
            "i_stems": len(i),
            "deflated_bytes": member_bytes(payload),
            "sha256": sha256(payload).hexdigest(),
        }
    report = {"exp15_training_sha256": training_digest(counts), "members": members}
    (args.output / "design.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
