import re
from collections import Counter, defaultdict
from typing import TypedDict

from llm_linguistics.chart import Derivation
from llm_linguistics.data import read_json
from llm_linguistics.mdl import predict

from ..evaluation.archive import pack_model
from ..evaluation.replay import (
    REFERENCE,
    consensus_errors,
    reference_archive,
    structural_archive,
    without_repairs,
)
from ..experiment.observations import through_exp16
from ..model import Grammar
from ..model.text import is_japanese
from .trees import english_derivation

AGREEMENT_SUFFIX = re.compile(
    r"_(?:BOUND_)?(?:first|third|plural)(?:_male|_female|_unknown|_person|_animal|_inanimate)?$"
)
REFERENT_SUFFIX = re.compile(r"_(?:male|female|unknown|person|animal|inanimate)$")


class ConditionCoverage(TypedDict):
    language: str
    condition: str
    texts: int
    reference_errors: int
    candidate_errors: int
    fixed: int
    introduced: int


def compare_coverage(*, structural: bool = False) -> dict:
    history = through_exp16(include_conditions=True)
    final = read_json(REFERENCE / "final" / "frozen.json")
    if history.digest != final["training_sha256"] or history.conditions is None:
        raise ValueError("The annotated training corpus does not match the exp16 checkpoint.")
    reference, candidate = without_repairs(reference_archive(final["model"]), pack_model())
    if structural:
        reference = structural_archive(reference)
        candidate = structural_archive(candidate)

    examples = [("text", text) for text in history.counts]
    old = consensus_errors(examples, predict(reference, examples), history.counts)
    new = consensus_errors(examples, predict(candidate, examples), history.counts)
    grouped: dict[tuple[str, str], set[str]] = defaultdict(set)
    for text, conditions in history.conditions.items():
        if len(history.counts[text]) == 1:
            for condition in conditions:
                grouped[condition].add(text)

    coverage: list[ConditionCoverage] = []
    for (language, condition), texts in grouped.items():
        before, after = texts & old, texts & new
        coverage.append(
            {
                "language": language,
                "condition": condition,
                "texts": len(texts),
                "reference_errors": len(before),
                "candidate_errors": len(after),
                "fixed": len(before - after),
                "introduced": len(after - before),
            }
        )
    coverage.sort(key=lambda row: (-row["candidate_errors"], row["language"], row["condition"]))
    return {
        "corpus_sha256": history.digest,
        "layer": "structural" if structural else "surface_patterns",
        "reference_errors": len(old),
        "candidate_errors": len(new),
        "conditions": coverage,
    }


def rule_family(symbol: str) -> str:
    return REFERENT_SUFFIX.sub("", AGREEMENT_SUFFIX.sub("", symbol))


def production_families(parsed: Derivation) -> set[str]:
    productions = set()
    pending = [parsed]
    while pending:
        node = pending.pop()
        if node.children:
            expansion = " ".join(rule_family(child.symbol) for child in node.children)
        elif not node.symbol.startswith("@") and node.start == node.end:
            expansion = "ε"
        else:
            continue
        productions.add(f"{rule_family(node.symbol)} -> {expansion}")
        pending.extend(node.children)
    return productions


def english_rule_coverage() -> dict:
    history = through_exp16()
    grammar = Grammar()
    judgments: dict[str, Counter[bool]] = defaultdict(Counter)
    rejected_examples: dict[str, list[str]] = defaultdict(list)
    parsed_texts = 0
    for text, votes in history.counts.items():
        if len(votes) != 1 or is_japanese(text) or not grammar.licenses(text):
            continue
        derivation = english_derivation(grammar.english, text)
        if derivation is None:
            continue
        parsed, _ = derivation
        parsed_texts += 1
        observed = next(iter(votes))
        for production in production_families(parsed):
            judgments[production][observed] += 1
            examples = rejected_examples[production]
            if not observed and len(examples) < 3:
                examples.append(text)

    ranked = sorted(
        (key for key, counts in judgments.items() if counts[False] and counts.total() >= 5),
        key=lambda key: (
            -judgments[key][False] / judgments[key].total(),
            -judgments[key][False],
            key,
        ),
    )
    return {
        "corpus_sha256": history.digest,
        "english_texts_with_structural_parses": parsed_texts,
        "productions": [
            {
                "production": key,
                "observed_acceptances": judgments[key][True],
                "observed_rejections": judgments[key][False],
                "examples_of_rejections": rejected_examples[key],
            }
            for key in ranked[:30]
        ],
    }
