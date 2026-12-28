# Japanese grammar: adversarial cycles

Run from the repository root. If uv dependency resolution is unavailable, use
`PYTHONPATH=src:. python3 -m workspace.exp_3.cycle` with Python 3.12 or later. Every round uses novel candidate pairs proposed by
independent red-team agents; their hypothesized labels are not observations.

1. Place JSON arrays of `{phenomenon, good, bad, rationale}` in
   `proposals/round_NNN/`. Give the red team the current implementation and
   previously observed sentences; ask it to target failures, preferably with known vocabulary.
2. Commit the theory, then freeze predictions and randomized, pair-separated prompts.

   ```sh
   uv run python -m workspace.exp_3.cycle prepare round_NNN --seed 2026122901
   uv run llm-linguistics pending workspace/exp_3/rounds/round_NNN
   ```

3. Commit the frozen artifacts. Query a fresh exact-model respondent per prompt as
   specified in AGENTS.md. Record its unmodified response with `llm-linguistics record`.
4. Score, revise theory, commit, run regressions and repeat on fresh proposals.

   ```sh
   uv run python -m workspace.exp_3.cycle score round_NNN
   uv run python -m workspace.exp_3.cycle regression /tmp/regression-REV.json
   ```

Frozen scores measure adversarial generalization, not representative accuracy. From
round 3, predictions also include a semantic case-selection ablation (`structural`).
From round 4, `blind.json` is a separate control: the author sees only vocabulary
and prior sentences, never the theory or observations. Scores are separated by proposal
source. Regression scores on observed cases are in-sample.

## Manual evaluation

`cycle snapshot` archives the current regression report and vocabulary at its theory revision.

```sh
uv run python -m workspace.exp_3.cycle vocabulary --format markdown
uv run python -m workspace.exp_3.cycle vocabulary --format surfaces
uv run python -m workspace.exp_3.cycle judge '家を出た。' '家を読んだ。'
# Or enter one sentence per line; Ctrl-D to exit.
uv run python -m workspace.exp_3.cycle judge
```
