# exp20 — Bilingual X-bar projections

English and Japanese share a compiler for heads, intermediate projections, and maximal projections. Its head–complement order is set per projection. English uses it for N, V, A, and P. The Japanese subgrammar uses it for N, V, A, and postpositional case phrases, with predicate frames that distinguish selected complements from adjuncts. The existing Japanese recognizer handles clauses outside the subgrammar's lexical and structural scope.

```sh
PYTHONPATH=src uv run python -m workspace.exp_20 inspect '本を学生が読んだ。'
PYTHONPATH=src uv run python -m workspace.exp_20 compare
```

The [comparison](evaluation/results.json) uses all 15,367 texts and 16,559 judgments through exp16. It uses the frozen exp17 archive and reports ZIP and matched encodings, including a run with a common English lexical scope. All scores include executable source, lexicon, full-text corrections for unanimous observations, and the residual cost of mixed judgments.
