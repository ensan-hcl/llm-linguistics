# Japanese grammaticality with theory minimization

Starting from the final exp3 theory, seek a smaller executable account of GPT-6.1
Terra's judgments. In each revision, address counterexamples and try to merge or
remove grammatical assumptions in the same change. Prefer simpler candidates
when predictive performance is comparable.

The active theory lives in `grammar.py`. Experimental variants live in
`probes/`. The two search commands share calibration and scoring in `search/`.

From the repository root:

```sh
uv run python -m workspace.exp_4.cycle prepare round_001 --seed 2026122901
uv run llm-linguistics pending workspace/exp_4/rounds/round_001
uv run python -m workspace.exp_4.cycle score round_001
uv run python -m workspace.exp_4.cycle compare /tmp/exp4-regression.json
```

Commit the theory and pair proposals before freezing. Commit the frozen inputs
before obtaining fresh, tool-free observations using `llm-linguistics record`
and the protocol in `AGENTS.md`. `adversarial.json` targets current theory gaps.
`transfer.json` contains preselected contrasts for evaluating transfer. Proposal
labels are conjectures. `score` uses frozen predictions, while `compare` runs
the current grammar on completed exp2, exp3, and exp4 observations.

Use `prepare --backend codex` for a separate event-audited CLI run, then run
`llm-linguistics collect RUN`. Keep CLI runs and agent runs identifiable by backend.

`prepare --dictionary-probe` compares the closed grammar with optional lexical
entries from SudachiPy 0.7.0 and SudachiDict small 20261015. `--valency JMdict_e.gz`
also freezes a variant with [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html)
transitivity tags. Its checksum and the applied tags are recorded with the run
under the [EDRDG dictionary licence](https://www.edrdg.org/edrdg/licence.html).

`stats` counts source rule sites and conditional expressions in the active
grammar methods, along with selected dictionary declarations. Expanded grammar
counts are recorded separately. These are proxies and have no combined score.
