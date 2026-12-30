# Reversible compression of exp13

The English lexicon generates regular plurals and verb forms from stored
stems. Lexical differences add or remove generated tags, recovering the
original categories exactly. The Japanese suffix inventory keeps a stem
when it changes the decision of its longest shorter suffix. Literal
repair keys are preserved.

The executable ZIP includes the decoder and compressed tables. Verification
compares its answers with the archived exp13 on the original corpus and
the 100 gate regression cases. [Results](results.json)

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_14.experiment
```

Use `--fit` to repeat the compression search. The lexical sources are
the same as [exp13](../exp_13/README.md).
