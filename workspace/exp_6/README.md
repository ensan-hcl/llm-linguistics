# Japanese clauses with typed head constraints

Exp6 tests an HPSG-inspired treatment of clause-internal dependents.
A head specifies valence, possible dependents, and linear order.
The shared chart combines recognized constituents with partial argument
features. It can close an argument list when the minimum valence is met.
The case constraints and the word-order constraints can be inspected
separately in `features.py`.

An accusative can be attached on either side of a nominative. An ordered
negative-polarity item blocks subsequent nominatives and restricts subsequent
topics to lexical topics. A floating subject count fills a nominative slot
and is licensed at the left edge. The event-existential frame requires a
nominative. `feature_rules.py` exposes these constraints to the chart on
demand. The phrase schemas and the local lexicon provide the constituents
recognized by those constraints.

From the repository root with the project environment installed.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_6.evaluate workspace/exp_4
PYTHONPATH=src uv run --no-sync pytest workspace/exp_6/tests
```

The evaluation scores each recorded judgment, including repeats.
[report.json](report.json) covers 3,503 judgments on 2,579 distinct sentences.
Frozen exp5 predictions come from `4290861`. Acceptance and lexical coverage
agree on every sentence. Both versions match 2,278 recorded judgments.

| Measure | exp5 | exp6 |
| --- | ---: | ---: |
| Syntax and recognition source, UTF-8 bytes | 19,355 | 24,329 |
| Distinct argument languages | 52 | 52 |
| Grounded productions | 3,963 | 5,521 |
| Distinct lexical surfaces | 39,262 | 39,262 |

The source count includes the feature adapter. The production count for exp6
expands all reachable feature signs and includes 3,040 fixed productions.
The exp5 count uses its compiled grammar. For the structural check, compare
the finite argument languages over constituent categories. Replacing matching
argument languages with common symbols gives the same root class in the two
phrase grammars.
