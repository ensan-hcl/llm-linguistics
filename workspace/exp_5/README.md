# Japanese grammar with local case features

Reimplement the Japanese grammaticality model with a smaller source description and
compare every recorded exp4 judgment. A predicate frame specifies its subject and
object types and its adjuncts. The same argument-list rules apply to each frame.
Indexed NPIs constrain the order of nominatives in negative clauses. Nominal
heads pass their type through modification and coordination.

`phrases.cfg` declares phrase and clause structure. `syntax.py` defines the
nominal and predicate families and compiles their finite features to CFG
productions. `grammar.py` runs the shared chart recognizer. The vocabulary and
inflection data are local.

Run from the repository root with the project environment already installed.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_5.evaluate workspace/exp_4
PYTHONPATH=src uv run --no-sync pytest workspace/exp_5/tests
```

[report.json](report.json) scores each item in each recorded
response, including repeats. Recognition is evaluated once per
distinct sentence. `exp4_predictions.json` records the final closed-lexicon
exp4 predictions and lexical coverage as bit strings indexed by the sorted
distinct sentences, whose SHA-256 digest is included.

Source size includes the rule compiler. The whole-model count also includes
the local lexicon and morphology.

| Size | exp4 | Initial exp5 | Factored exp5 |
| --- | ---: | ---: | ---: |
| Syntax and recognition source, UTF-8 bytes | 24,815 | 16,905 | 17,169 |
| Whole model source, UTF-8 bytes | 60,730 | 49,431 | 35,022 |
| Compiled productions | 6,632 | 5,106 | 4,001 |
| Distinct lexical surfaces | 39,262 | 39,262 | 39,262 |

Verb lemmas have one inventory entry each. Ordinary noun membership is
derived from the noun groups and the remaining untyped nouns. Auxiliary
constructions share input categories across inflections. Resultative and
event-existential predicates share the morphology of `ある`.

The initial exp5 and exp4 root languages agree after removing eight
undefined exp4 predicate symbols that its recognizer treated as literal
text. Inlining the new groups, aligning the shared lexical categories,
and refining the nonterminal partitions gives the same root class for
both exp5 versions.
