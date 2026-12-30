# Revising the bilingual grammar

Exp16 starts from the final exp15 grammar and its training observations.
Each cycle uses errors on the preceding batch to screen changes to CFG
productions, case constraints, inflection and lexical categories. The
first cycle uses the final exp15 batch for feedback. From cycle 8,
screening also samples earlier structural errors by language and
judgment and can retain a second candidate in each family.

Cycle 17 compares a factorial design for lexical storage. English
can infer default lexical categories or store verb stems with
productive inflection and irregular entries. Japanese can replace
the full adjective list with productive suffix classes and common
stems, optionally retaining stems that fired in the exp15 corpus.
Later cycles rotate competing layouts and continue rule revisions
from the selected version. [Lexical resources](resources/design.json)

From cycle 22, each preceding batch also receives an independently
authored new hypothesis with the error evidence and executable source
change recorded under [directions](directions/). A whole-program
simplification remains an explicit alternative.

Each shortlisted revision and the unchanged grammar receives the exact
sentence repairs it still needs for all observations available at that
point. The comparison counts the compressed executable grammar,
lexicon, literal keys and mixed-judgment cost. From cycle 2, the packer
also tries emitting changes directly into the grammar's source. The
fixed program with the lowest training MDL supplies the adopted
predictions. The best revision and literal-only control are scored on
the same next 50 English and 50 Japanese sentences.

GPT-6.1 Terra answers one sentence per fresh session at low effort. The
final archive refits the last adopted program's exact repairs on all
observations. Its prospective score is recorded in cycle 50 before
that refit.

[Protocol](protocol.json) · [Results](results.json) · [Rounds](rounds/) ·
[Final training fit](final/frozen.json) · [Final comparison](final/comparison.json) ·
[Fixed pre-redesign control](final/prospective_resource_control.json) ·
[Exp12 replay comparison](exp12_comparison.json)

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_16.cycle BLiMP.zip in_domain_train-v1.0.json
```

The source snapshots are the same as for the [exp15 panels](../exp_15/README.md).
