import json
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from llm_linguistics.collection import DEFAULT_MODEL, load_responses
from llm_linguistics.data import Run
from llm_linguistics.mdl import Example

WORKSPACE = Path(__file__).resolve().parents[2]
LANGUAGES = ("en", "ja", "zh")
Counts = dict[Example, Counter[bool]]


@dataclass(frozen=True)
class Corpus:
    counts: Counts
    sources: dict[str, dict[str, int]]

    @property
    def digest(self) -> str:
        rows = [
            [lang, text, votes[False], votes[True]] for (lang, text), votes in self.counts.items()
        ]
        return sha256(
            json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        ).hexdigest()

    @property
    def size(self) -> dict[str, dict[str, int]]:
        return {
            language: {
                "texts": sum(lang == language for lang, _ in self.counts),
                "judgments": sum(
                    votes.total() for (lang, _), votes in self.counts.items() if lang == language
                ),
            }
            for language in LANGUAGES
        }


def through_exp22() -> Corpus:
    observations: Counts = {}
    sources = {}
    sessions = set()
    roots = (
        *(f"exp_{index}" for index in range(1, 10)),
        "benchmarks/diagnostic_gate/runs",
        "exp_15/rounds",
        "exp_16/rounds",
        "exp_18/observations",
        "exp_19/observations",
        "exp_22/rounds",
    )
    for root in roots:
        modern = root.startswith(("exp_15/", "exp_16/", "exp_18/", "exp_19/", "exp_22/"))
        source_counts: Counter = Counter()
        for manifest in sorted((WORKSPACE / root).rglob("manifest.json")):
            run = Run.load(manifest.parent)
            responses = load_responses(manifest.parent, run)
            if len(responses) != len(run.requests) or run.language not in LANGUAGES:
                raise ValueError(f"Incomplete or unknown-language observations at {manifest}.")
            if modern and (run.model, run.effort, run.backend, run.batch_size, run.repeats) != (
                DEFAULT_MODEL,
                "low",
                "codex",
                1,
                1,
            ):
                raise ValueError(f"Unexpected singleton conditions at {manifest}.")
            items = {item.id: item.sentence for item in run.items}
            for response in responses:
                if modern and (
                    response.audit != "codex_events"
                    or len(response.answers) != 1
                    or response.source_id in sessions
                ):
                    raise ValueError(f"Invalid singleton observation at {manifest}.")
                sessions.add(response.source_id)
                for key, answer in response.answers.items():
                    observations.setdefault((run.language, items[key]), Counter())[answer] += 1
                    source_counts[run.language] += 1
        if source_counts:
            sources[root] = dict(source_counts)
    if sum(votes.total() for votes in observations.values()) != 21627:
        raise ValueError("Expected 16,559 core, 68 later probes and 5,000 Mandarin judgments.")
    return Corpus(dict(sorted(observations.items())), sources)
