from collections import Counter, defaultdict

from llm_linguistics.chart import Rule, recognize

from ..experiment.observations import through_exp16
from ..model import Grammar
from ..model.frames import licenses_frames
from ..model.polarity import licenses_polarity
from ..model.text import is_japanese


def without_object_capacity(rules: dict[str, list[Rule]]) -> dict[str, list[Rule]]:
    complements = {"TRANSITIVE": "OBJECT_TAIL", "OBJECTLESS": "AFTER_OBJECT"}
    relaxed = {}
    for head, expansions in rules.items():
        alternatives = []
        for expansion in expansions:
            if len(expansion) == 2:
                terminal, tail = expansion
                family = terminal.removeprefix("@").split("_", 1)[0]
                complement = complements.get(family)
                if complement and tail.startswith(complement):
                    expansion = (terminal, "TAIL" + tail.removeprefix(complement))
            alternatives.append(expansion)
        relaxed[head] = alternatives
    return relaxed


def shared_constraint_coverage() -> dict:
    history = through_exp16()
    grammar = Grammar()
    relaxed = without_object_capacity(grammar.english.rules)
    coverage: dict[str, Counter[str]] = defaultdict(Counter)

    for text, votes in history.counts.items():
        if len(votes) != 1:
            continue
        expected = next(iter(votes))
        language = "ja" if is_japanese(text) else "en"
        polarity = licenses_polarity(text)
        frames = licenses_frames(text)
        if language == "ja":
            parsed = (polarity or frames) and grammar.japanese.accepts(text)
            without_frames = parsed and polarity
        else:
            chart = grammar.english.chart_input(text)
            parsed = without_frames = False
            if chart is not None:
                surface, _, lexicon = chart
                parsed = recognize(surface, grammar.english.rules, lexicon)
                without_frames = polarity and recognize(surface, relaxed, lexicon)

        counts = coverage[language]
        counts["texts"] += 1
        counts["structural_errors"] += (parsed and frames and polarity) != expected
        counts["errors_without_polarity"] += (parsed and frames) != expected
        label = "errors_without_case_check" if language == "ja" else "errors_without_object_limits"
        counts[label] += without_frames != expected

    return {
        "corpus_sha256": history.digest,
        "layer": "structural",
        "languages": {name: dict(counts) for name, counts in sorted(coverage.items())},
    }
