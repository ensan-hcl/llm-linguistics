# Refactored bilingual grammar

Exp17 contains its own English and Japanese grammar, lexicons, and
literal repairs. Evaluation uses the saved observations through exp16.

- [model](model/) contains the executable theory.
- [experiment](experiment/) loads observations, freezes candidates, and collects judgments.
- [evaluation](evaluation/) packages theories, scores MDL, and replays historical rounds.
- [analysis](analysis/) compares counterexamples and inspects prediction layers.

```sh
PYTHONPATH=src uv run python -m workspace.exp_17 verify
PYTHONPATH=src uv run python -m workspace.exp_17 coverage
PYTHONPATH=src uv run python -m workspace.exp_17 coverage --rules
PYTHONPATH=src uv run python -m workspace.exp_17 inspect --tree 'The tea has cooled.'
PYTHONPATH=src uv run python -m workspace.exp_17 pack exp17.zip
```

`packing` compares ordinary and bundled source archives for exp16 and
exp17, including a comparison with matching lexicon and repair encodings.
Use `packing --repertoire verbs-and-nouns` to compare a shared lexical scope.
`pack --bundle exp17.zip` writes the bundled form.
`compare NAME=MODEL_DIRECTORY` refits the exact repairs for a candidate
and scores it on the full saved corpus. Add `--normalized` to include
the matching lexicon and repair encodings.
Use `packing --components` to see the source, lexicon, and repair costs.

`coverage --rules` profiles one derivation for each unanimously
judged English text admitted by the structural grammar.
`coverage --contrasts` checks observed pairs separated by one English
token or Japanese character edit before surface patterns and repairs.
`coverage --ablation` measures the contribution of polarity and argument constraints.
`verify --independent-queries` repeats every query in a fresh process
and checks that shuffling the corpus preserves each answer.

Use `cycle BLiMP.zip in_domain_train-v1.0.json --output RUN --prepare-only`
to freeze the first pending round. Additional models can be compared
with `--candidate NAME=MODEL_DIRECTORY`. A model directory uses the
same layout as [model](model/). Running the same command without
`--prepare-only` collects or resumes the frozen observations.
