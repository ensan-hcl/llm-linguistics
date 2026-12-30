import re
from collections import Counter
from dataclasses import dataclass

from .seed.english import TOKEN
from .seed.grammar import JAPANESE
from .seed.learned import Grammar
from .seed.revised import Operation

FAMILIES = ("syntax", "morphology", "lexicon")


@dataclass(frozen=True, slots=True)
class Edit:
    name: str
    family: str
    operations: tuple[Operation, ...]


def language(text: str) -> str:
    return "ja" if JAPANESE.search(text) else "en"


def operation_language(operation: Operation) -> str:
    if operation[0] in {"source_edit", "patterns_subset"}:
        return operation[1]
    return "ja" if operation[0].startswith("ja_") else "en"


def cfg(name: str, *rules: tuple[str, str], remove: bool = False) -> Edit:
    operation = "cfg_remove" if remove else "cfg_add"
    return Edit(name, "syntax", tuple((operation, head, rhs) for head, rhs in rules))


def constraint(name: str, family: str, pattern: str) -> Edit:
    return Edit(name, family, ((f"ja_{family}", pattern),))


GRAMMATICAL = (
    cfg("relative_object", ("NP_SG", "NP_SG @SUBORD SIMPLE"), ("NP_PL", "NP_PL @SUBORD SIMPLE")),
    cfg(
        "relative_subject",
        ("NP_SG", "NP_SG @SUBORD PRED_third"),
        ("NP_PL", "NP_PL @SUBORD PRED_plural"),
    ),
    cfg("free_relative", ("OBJECT", "EMBED"), ("NP_SG", "EMBED")),
    cfg("gerund_object", ("OBJECT", "PROGRESSIVE")),
    cfg("gerund_subject", ("SUBJ_third", "PROGRESSIVE")),
    cfg("adjective_object_modifier", ("OBJECT", "OBJECT @ADJ")),
    cfg("left_adverbial_clause", ("CLAUSE", "@SUBORD CLAUSE @COMMA SIMPLE")),
    cfg("left_temporal_frame", ("CLAUSE", "@TIME @TIME_UNIT SIMPLE")),
    cfg("comparative_complement", ("BCOMP", "@ADJ @THAN OBJECT"), ("BCOMP", "@ADJ @THAN SIMPLE")),
    cfg("plural_existential_lower_agreement", ("SIMPLE", "@THERE @BE_third NP_PL")),
    cfg("non_finite_subject", ("SUBJ_third", "INFINITIVE")),
    cfg("clausal_subject", ("SUBJ_third", "@SUBORD CLAUSE")),
    cfg("nominal_apposition", ("NP_SG", "NP_SG @COMMA NP_SG")),
    cfg("object_after_adverb", ("TAIL", "@ADVERB OBJECT TAIL")),
    cfg("postposed_finite_subject", ("SIMPLE", "PP @V_PAST NP_SG"), ("SIMPLE", "PP @V_PAST NP_PL")),
    cfg("unmarked_infinitival_complement", ("BARE", "@V_BASE OBJECT INFINITIVE")),
    cfg("require_overt_complementizer", ("TAIL", "CLAUSE"), remove=True),
    cfg("restrict_two_adjacent_objects", ("TAIL", "OBJECT TAIL"), remove=True),
    cfg(
        "restrict_clausal_inversion_fragments",
        ("QUESTION", "@BE_first SUBJ_first"),
        ("QUESTION", "@BE_third SUBJ_third"),
        ("QUESTION", "@BE_plural SUBJ_plural"),
        remove=True,
    ),
    constraint("adjacent_case_particles", "syntax", r"[がをへ][がをへ](?=[一-龯ァ-ヿ])"),
    constraint("duplicated_topic_marker", "syntax", r"はは(?=[一-龯ァ-ヿ])"),
    constraint("object_before_predicative_copula", "syntax", r"を(?:です|だった|でした)$"),
    constraint("genitive_before_direct_object", "syntax", r"のを(?:する|した|します)$"),
    constraint("bare_case_at_end", "syntax", r"[がをへ](?:ね|よ)?$"),
    constraint(
        "stacked_subject_object", "syntax", r"が[^、。て]{1,10}が[^、。て]{1,10}を[^、。]+$"
    ),
    constraint("case_before_clause_ending", "syntax", r"[がをへ](?:かもしれない|でしょう)$"),
    constraint("finite_before_past_copula", "morphology", r"(?:ました|ません)でし(?:た|ょう)$"),
    constraint("consonant_before_polite_past", "morphology", r"[くぐぶむぬうつる]ました$"),
    constraint("past_before_polite_imperative", "morphology", r"(?:った|いた|んだ)ください$"),
    constraint("adjective_before_plain_copula", "morphology", r"(?:かった|くない)だ(?:よ|ね)?$"),
    constraint("double_negative_affix", "morphology", r"(?:ないない|なかったない)$"),
    constraint("nonfinite_polite_collision", "morphology", r"(?:する|できる)ます$"),
    constraint("double_causative_affix", "morphology", r"(?:させさせ|せせ)(?:る|た|ない)$"),
    *(
        Edit(f"productive_{suffix}", "morphology", (("en_inflect", suffix),))
        for suffix in ("ed", "ing", "s", "ly")
    ),
    Edit("comparative_word", "lexicon", (("en_tag", "than", "THAN"),)),
    Edit("predicative_only_adjectives", "lexicon", (("en_untag", "asleep", "ADJ"),)),
    Edit(
        "common_mass_senses",
        "lexicon",
        (
            ("en_tag", "equipment", "N_MASS"),
            ("en_tag", "furniture", "N_MASS"),
            ("en_tag", "advice", "N_MASS"),
            ("en_tag", "luggage", "N_MASS"),
        ),
    ),
)


def english_lexical(text: str, expected: bool, grammar: Grammar) -> set[tuple[str, str, str]]:
    words = TOKEN.findall(text.rstrip(".?!").replace("’", "'"))
    suggestions = set()
    for index, token in enumerate(words):
        word = token.lower()
        if not re.fullmatch(r"[a-z]{3,20}", word) or word in grammar.english.closed:
            continue
        tags = grammar.english.categories(token, index)
        before = words[index - 1].lower() if index else ""
        after = words[index + 1].lower() if index + 1 < len(words) else ""
        possible = set()
        if before in {"can", "could", "to", "will", "would", "may", "might", "should"}:
            possible.add("V_BASE")
        if before in {"was", "were", "is", "are", "been", "am"} and word.endswith("ing"):
            possible.add("V_ING")
        if before in {"has", "had", "have", "been"}:
            possible.add("V_PART")
        if word.endswith("ed"):
            possible.update(("V_PAST", "V_PART"))
        if word.endswith("ly"):
            possible.add("ADVERB")
        if before in {"a", "an", "the", "this", "that", "each", "every"} and after:
            possible.add("ADJ")
        if index in (1, 2, 3) and before not in {"a", "an", "the", "this", "that", "each", "every"}:
            possible.add("V_SG" if word.endswith("s") else "V_PAST")
        possible = possible - tags if expected else possible & tags
        suggestions.update(("en_tag" if expected else "en_untag", word, tag) for tag in possible)
    return suggestions


def japanese_lexical(text: str, expected: bool) -> set[tuple[str, str]]:
    pattern = r"([一-龯ァ-ヿー][一-龯ァ-ヿーぁ-ん]{0,3})い(?:です|だ|だった|でした)?[。！？?!」]?$"
    tail = re.search(pattern, text)
    if tail is None:
        return set()
    word = tail[1]
    return {
        ("ja_i" if expected else "ja_na", word[i:])
        for i in range(len(word))
        if re.match(r"[一-龯ァ-ヿー]", word[i:])
    }


def lexical_edits(misses: list[tuple[str, bool]], grammar: Grammar) -> list[Edit]:
    votes: Counter[Operation] = Counter()
    for text, expected in misses:
        suggestions = (
            japanese_lexical(text, expected)
            if language(text) == "ja"
            else english_lexical(text, expected, grammar)
        )
        votes.update(sorted(suggestions))
    ranked = sorted(votes, key=lambda op: (-votes[op], op))
    chosen = ranked[:20]
    if len(ranked) > 20:
        chosen += ranked[20:30]
    edits = [Edit("/".join(operation), "lexicon", (operation,)) for operation in chosen]
    if len(chosen) >= 4:
        edits.append(Edit("recurrent_lexical_categories", "lexicon", tuple(chosen[:8])))
    return edits
