# exp21 — Bilingual X-bar projections with copy chains

The bilingual projections of exp20 are implemented locally with a shared copy operation for questions, relatives, and direct passives. The two copies occupy different structural positions. English questions pronounce the upper copy and Japanese in-situ questions pronounce the lower one. The chart retains both positions in a derivation. Japanese relatives in covered clause patterns are charted as separate predicates and can attach to a matrix nominal.

```sh
PYTHONPATH=src uv run python -m workspace.exp_21 inspect 'The memo that the teacher read disappeared.'
PYTHONPATH=src uv run python -m workspace.exp_21 spellout ja_operator '{upper}学生が{lower}読んだか。' '何を'
PYTHONPATH=src uv run python -m workspace.exp_21 compare
```

Spell-out takes a frame with two positions and a filler, then checks the realized sentence and its chain against the same grammar. The Japanese subgrammar covers selected predicate frames. The earlier Japanese recognizer supplies coverage outside that scope.

The [comparison](evaluation/results.json) uses the same saved observations, English lexicon, and correction encoding as exp20. It includes frozen archives for both comparators. No new judgments were collected.
