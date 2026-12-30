# Structural checks before repair

The English grammar recognizes clauses with subject agreement, auxiliary
chains, and noun-phrase and pronoun-case constraints. The Japanese checker
tracks incompatible particle sequences, inflection chains, and predicate
endings. Both return a binary answer for one input sentence.

Exact-text rules repair the unanimous judgments in the original exp1–9
observations. The lexical tables are included in the theory ZIP.
[Compression results](results.json) · [Frozen gate evaluation](gate_results.json) ·
[Gate regression after rule fixes](gate_regression_results.json)

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_13.experiment
```

`build_lexicon --compact` builds the lexical tables from WordNet, UniMorph,
JMdict, and the original observations. The frozen evaluation scored the
original packaged theory. The regression report uses the same gate after
its failures informed changes to the structural rules.
