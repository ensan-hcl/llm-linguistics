# Japanese grammar with local case features

Reimplement the Japanese grammaticality model with a smaller source description and
compare every recorded exp4 judgment. A predicate frame specifies its subject and
object types and its adjuncts. The same argument-list rules apply to each frame.
An ordered NPI closes the nominative positions. An accusative can occur
anywhere in the resulting sequence, with frame-licensed modifiers between
arguments. Nominal heads pass their type through modification and coordination.

`phrases.cfg` declares phrase rules and nominal templates. `syntax.py`
compiles case frames and predicate families to CFG productions. `grammar.py` runs the shared chart recognizer. The vocabulary and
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

| Size | exp4 | Initial exp5 | Factored exp5 | Current exp5 |
| --- | ---: | ---: | ---: | ---: |
| Syntax and recognition source, UTF-8 bytes | 24,815 | 16,905 | 17,169 | 19,355 |
| Whole model source, UTF-8 bytes | 60,730 | 49,431 | 35,022 | 43,959 |
| Compiled productions | 6,632 | 5,106 | 4,001 | 3,963 |
| Distinct lexical surfaces | 39,262 | 39,262 | 39,262 | 39,262 |

Each inventory group lists one word per line. Ordinary noun membership is
derived from the noun groups and the remaining untyped nouns. Auxiliary
constructions share input categories across inflections. Resultative and
event-existential predicates share the morphology of `ある`.

The initial exp5 and exp4 root languages agree after removing eight
undefined exp4 predicate symbols that its recognizer treated as literal
text. The first two exp5 versions have equivalent root categories after
inlining the grouped alternatives and aligning the lexical categories.
The current case-sequence rules and their predecessors recognize the same
sequences of arguments and modifiers in each frame. Replacing those case
sequences with matching categories gives the same root class.
