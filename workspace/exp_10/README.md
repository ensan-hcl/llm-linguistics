# Binary theory compression

The model takes one sentence and returns a binary judgment. Its rules match
English token sequences or Japanese character sequences. An ordered rule
can also require a later sequence. Sentence-specific flips handle the
remaining unanimous judgments.

The search keeps changes that shorten the compressed rule data. The final
score counts the executable ZIP and the mixed-judgment cost from exp9.
Every candidate is checked against all unanimous observations.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_10.experiment
```

Use `--fit` to repeat the rule search or `--bundle /tmp/exp10.zip` to export
the executable theory. [Results](results.json)
