from collections.abc import Iterable
from enum import StrEnum
from io import BytesIO
from zipfile import ZipFile

from ..model.english import adverb_stems, comparative_stems, negative_adjective_stems
from ..model.english_lexicon import inflection_stems
from ..model.storage import (
    DERIVATIONS,
    DOUBLED_CODA,
    adverb_form,
    derived_forms,
    regular_forms,
)
from ..model.text import is_japanese, tokens_for
from .archive import replace_member
from .lexicon_encoding import encode_indexed_words, indexed_words


class Repertoire(StrEnum):
    OBSERVED = "observed"
    VERBS = "verbs"
    VERBS_AND_NOUNS = "verbs-and-nouns"


def surface_vocabulary(texts: Iterable[str]) -> set[str]:
    return {
        token.lower()
        for text in texts
        if not is_japanese(text)
        for keep_contraction in (False, True)
        for split_positive_clitics in (False, True)
        for token in tokens_for(
            text,
            keep_contraction=keep_contraction,
            split_positive_clitics=split_positive_clitics,
        )
    }


def decoded_categories(raw: dict[str, int], metadata: dict) -> dict[str, int]:
    tags = metadata["tags"]
    tag_mask = (1 << len(tags)) - 1
    decoded = raw.copy()
    for word, mask in derived_forms(raw, tags).items():
        decoded[word] = decoded.get(word, 0) ^ mask
    for word, mask in regular_forms(
        decoded, tags, metadata["morph"], metadata.get("orthography", 0)
    ).items():
        decoded[word] = decoded.get(word, 0) ^ mask
    return {word: mask & tag_mask for word, mask in decoded.items() if mask & tag_mask}


def restrict_lexicon(payload: bytes, vocabulary: set[str], repertoire: Repertoire) -> bytes:
    raw, metadata = indexed_words(payload)
    decoded = decoded_categories(raw, metadata)
    tags = metadata["tags"]
    flags = {tag: 1 << index for index, tag in enumerate(tags)}
    spelling_flags = (metadata["morph"] | DOUBLED_CODA) << len(tags)
    relevant = {base for word in vocabulary for base in inflection_stems(word)}
    modifier_stems = {
        stem for word in vocabulary for stem in comparative_stems(word) | adverb_stems(word)
    }
    relevant.update(modifier_stems)
    relevant.update(
        stem for word in vocabulary | modifier_stems for stem in negative_adjective_stems(word)
    )
    relevant.update(
        word
        for word, mask in decoded.items()
        if (mask & flags.get("ADJ", 0)) and adverb_form(word) in vocabulary
    )
    always = flags.get("ATTESTED_NAME", 0)
    persistent = always | flags.get("MASCULINE_NAME", 0) | flags.get("FEMININE_NAME", 0)
    if repertoire != Repertoire.OBSERVED:
        persistent |= sum(
            bit for role, bit in flags.items() if role.startswith(("V_", "LINK_", "CONTROL_"))
        )
    if repertoire == Repertoire.VERBS_AND_NOUNS:
        persistent |= flags.get("N_SG", 0) | flags.get("N_PL", 0)

    selected = {
        word: mask if word in relevant or mask & always else mask & persistent
        for word, mask in decoded.items()
    }
    encoded = {
        word: mask | (raw.get(word, 0) & spelling_flags) for word, mask in selected.items() if mask
    }
    generated = regular_forms(encoded, tags, metadata["morph"], metadata.get("orthography", 0))
    for word, mask in generated.items():
        # An observed root can keep known regular forms, but not generate a competing irregular.
        target = encoded.get(word, 0)
        if repertoire == Repertoire.OBSERVED and word not in relevant:
            target |= mask & decoded.get(word, 0)
        encoded[word] = target ^ mask

    for family, source, target, derive in DERIVATIONS:
        source_mask = flags.get(source, 0)
        target_mask = flags.get(target, 0)
        for word, mask in selected.items():
            if mask & source_mask and encoded.get(derived := derive(word), 0) & target_mask:
                encoded[word] = encoded.get(word, 0) | (family << len(tags))
                encoded[derived] ^= target_mask
    return encode_indexed_words(encoded, metadata)


def scope_archive(
    archive: bytes, package: str, vocabulary: set[str], repertoire: Repertoire
) -> bytes:
    member = f"{package}/en.bin"
    with ZipFile(BytesIO(archive)) as source:
        lexical_data = restrict_lexicon(source.read(member), vocabulary, repertoire)
    return replace_member(archive, member, lexical_data)
