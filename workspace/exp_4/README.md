# Japanese grammaticality with theory minimization

Seek a compact executable account of GPT-6.1 Terra's judgments. In each revision,
address counterexamples and try to merge or remove grammatical assumptions in the
same change. Prefer simpler candidates when predictive performance is comparable.

The entry point is `cycle.py` and the active theory is `grammar.py`.
`theory/` contains exp4's vocabulary, inflection code, and a local copy of the exp3 comparison grammar.
Earlier experiments' recorded judgments are optional comparison data when present.
`probes/` holds candidate grammars, `search/` holds searches and their shared
evaluation, `datasets/` holds external datasets and inventories, `templates/`
generates challenge pairs, and `analysis/` contains audits and summaries.
`diagnostics/` contains replications and their data.

From the repository root:

```sh
uv run python -m workspace.exp_4.cycle prepare round_001 --seed 2026122901
uv run llm-linguistics pending workspace/exp_4/rounds/round_001
uv run python -m workspace.exp_4.cycle score round_001
uv run python -m workspace.exp_4.cycle compare /tmp/exp4-regression.json
```

```sh
uv run python -m workspace.exp_4.search.frame_search /tmp/exp4-frames.json --compiled
uv run python -m workspace.exp_4.search.role_search /tmp/exp4-roles.json --through round_025 --seed 2026122933
uv run python -m workspace.exp_4.analysis.trajectory /tmp/exp4-trajectory.json --through round_025
uv run python -m workspace.exp_4.datasets.jcola freeze /path/to/JCoLA holdout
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
