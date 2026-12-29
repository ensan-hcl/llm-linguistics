from dataclasses import dataclass

GODAN = {
    "う": ("わ", "い", "え", "お", "って", "った"),
    "く": ("か", "き", "け", "こ", "いて", "いた"),
    "ぐ": ("が", "ぎ", "げ", "ご", "いで", "いだ"),
    "す": ("さ", "し", "せ", "そ", "して", "した"),
    "つ": ("た", "ち", "て", "と", "って", "った"),
    "ぬ": ("な", "に", "ね", "の", "んで", "んだ"),
    "ぶ": ("ば", "び", "べ", "ぼ", "んで", "んだ"),
    "む": ("ま", "み", "め", "も", "んで", "んだ"),
    "る": ("ら", "り", "れ", "ろ", "って", "った"),
}


@dataclass(frozen=True)
class Inflection:
    plain: str
    stem: str
    negative: str
    conditional: str
    volitional: str
    te: str
    past: str
    passive: str
    potential: str
    causative: str


def inflect(lemma: str, kind: str) -> Inflection:
    if kind == "godan":
        root = lemma[:-1]
        a, i, e, o, te, past = GODAN[lemma[-1]]
        if lemma in {"行く", "いく"}:
            te, past = "って", "った"
        return Inflection(
            plain=lemma,
            stem=root + i,
            negative="ない" if lemma == "ある" else root + a + "ない",
            conditional=root + e + "ば",
            volitional=root + o + "う",
            te=root + te,
            past=root + past,
            passive=root + a + "れる",
            potential=root + e + "る",
            causative=root + a + "せる",
        )
    if kind == "ichidan":
        root = lemma[:-1]
        return Inflection(
            plain=lemma,
            stem=root,
            negative=root + "ない",
            conditional=root + "れば",
            volitional=root + "よう",
            te=root + "て",
            past=root + "た",
            passive=root + "られる",
            potential=root + "られる",
            causative=root + "させる",
        )
    if kind == "suru":
        root = lemma[:-2]
        return Inflection(
            plain=lemma,
            stem=root + "し",
            negative=root + "しない",
            conditional=root + "すれば",
            volitional=root + "しよう",
            te=root + "して",
            past=root + "した",
            passive=root + "される",
            potential=root + "できる",
            causative=root + "させる",
        )
    if kind == "kuru":
        stem, base = ("き", "こ") if lemma == "くる" else ("来", "来")
        return Inflection(
            plain=lemma,
            stem=stem,
            negative=base + "ない",
            conditional=lemma[:-1] + "れば",
            volitional=base + "よう",
            te=stem + "て",
            past=stem + "た",
            passive=base + "られる",
            potential=base + "られる",
            causative=base + "させる",
        )
    raise ValueError(kind)


IMPERATIVES = {"来る": {"来い"}, "くる": {"こい"}, "くれる": {"くれ"}}


def verb_forms(verb: Inflection) -> dict[str, set[str]]:
    plain, stem, negative = verb.plain, verb.stem, verb.negative
    neg_root = negative[:-1]
    imperative = IMPERATIVES.get(plain)
    if imperative is None:
        if plain == stem.removesuffix("し") + "する" and stem.endswith("し"):
            imperative = {stem + "ろ", plain[:-2] + "せよ"}
        elif plain == stem + "る":
            imperative = {stem + "ろ", stem + "よ"}
        else:
            imperative = {verb.conditional[:-1]}
    return {
        "plain_pos": {plain, verb.past, verb.volitional},
        "plain_neg": {negative, neg_root + "かった"},
        "polite_pos": {stem + "ます", stem + "ました", stem + "ましょう"},
        "polite_neg": {stem + "ません", stem + "ませんでした"},
        "te_pos": {verb.te},
        "te_neg": {neg_root + "くて", negative + "で"},
        "cond_pos": {verb.conditional, verb.past + "ら"},
        "cond_neg": {neg_root + "ければ", neg_root + "かったら"},
        "stem_pos": {stem},
        "nonpast_pos": {plain},
        "nonpast_neg": {negative},
        "past_pos": {verb.past},
        "past_neg": {neg_root + "かった"},
        "directive_pos": imperative,
        "directive_neg": {plain + "な"},
        "naide_neg": {negative + "で"},
    }


def adjective_forms(lemma: str) -> dict[str, set[str]]:
    base_form = "よい" if lemma == "いい" else lemma
    stem = base_form[:-1]
    present = {lemma, base_form}
    past = {stem + "かった"}
    negative = (stem + "く", stem + "くは")

    def negatives(*endings: str) -> set[str]:
        return {prefix + suffix for prefix in negative for suffix in endings}

    return {
        "plain_pos": present | past,
        "plain_neg": negatives("ない", "なかった"),
        "nonpast_pos": present,
        "nonpast_neg": negatives("ない"),
        "past_pos": past,
        "past_neg": negatives("なかった"),
        "polite_pos": {form + "です" for form in (base_form, stem + "かった")},
        "polite_neg": negatives("ないです", "なかったです", "ありません")
        | {stem + "くはありませんでした"},
        "te_pos": {stem + "くて"},
        "te_neg": negatives("なくて"),
        "cond_pos": {stem + "ければ", stem + "かったら"},
        "cond_neg": negatives("なければ", "なかったら"),
    }
