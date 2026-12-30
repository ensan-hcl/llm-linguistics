# Compressed constant-1 repairs

Both theories return 0 on the same 1,938 repair sentences and 1 on the
other observed texts. The literal theory stores the repair strings
losslessly and defaults to 1 for any other string. The indexed theory
stores an XOR bit table. The input text selects positions in the table,
and its answers are guaranteed on the observation corpus. The same lookup
can return either binary value for a text outside the corpus.

ZIP sizes include the query code and rule data. Mixed-observation costs
use the same score as exp10.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_11.experiment
```

Use `--fit` to repeat the compression search or `--bundles /tmp/exp11`
to export executable ZIPs. [Results](results.json)
