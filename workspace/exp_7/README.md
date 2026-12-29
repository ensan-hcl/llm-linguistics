# English grammaticality with iterative theory minimization

Exp7 models GPT-6.1 Terra's judgments of standard contemporary English.
The executable grammar covers nominal agreement, auxiliary selection,
negative polarity, and long-distance dependencies within a controlled lexicon.

Each development round proposes adversarial and transfer contrasts, freezes
the current grammar's predictions, collects independent judgments, and
evaluates a revision. Revisions try to factor rules while addressing
counterexamples. The fifth panel uses new sentences and the grammar frozen
after round four. Each sentence in that panel is judged twice.

The runs use fresh low-effort agent sessions and the same direct judgment
prompt throughout. Pair members go to separate batches within a pass.
Each scored response retains the model's original JSON and its audited
session ID. The judgments are observations of the selected model.

## Results

| Panel | Frozen prediction matches | Matches after development |
| --- | ---: | ---: |
| Agreement and determiners | 18/24 | 24/24 |
| Polarity and scope | 12/24 | 24/24 |
| Questions and extraction | 14/24 | 24/24 |
| Clause boundaries | 19/24 | 24/24 |
| Held-out transfer | 43/48 | 43/48, frozen model |

The initial grammar at `e918293` matches 29 of the same 48 transfer
judgments. It can segment 13 of the 24 transfer sentences. On those 13
sentences, its score is 16/26 and the final grammar's score is 24/26.
The remaining errors concern the choice of `a` or `an`, an adjectival
infinitive, and negative polarity inside a definite noun phrase. The two
judgments differ on the definite noun phrase.

The English grammar grew from 150 to 764 productions as it took on more
constructions. Within round two, sharing auxiliary tails reduced a
candidate from 428 to 376 productions at the same observed accuracy.
Sharing modal projections and complementizer structure in round four cut
another candidate from 796 to 764 productions at the same observed
accuracy. Source size and rule-site counts are recorded separately.

## Running a round

From the repository root with the project environment installed. Commit
the panel's `cases.json` and grammar before preparing. Commit the frozen
manifest and predictions before obtaining observations.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_7.cycle prepare round_006 --seed 70206
PYTHONPATH=src uv run --no-sync python -m llm_linguistics pending workspace/exp_7/rounds/round_006
PYTHONPATH=src uv run --no-sync python -m workspace.exp_7.cycle score round_006
PYTHONPATH=src uv run --no-sync python -m workspace.exp_7.cycle compare /tmp/exp7-comparison.json
```

Record observations using the repository protocol. The per-round
`score.json` files preserve the immediate comparisons, and
[trajectory.json](trajectory.json) evaluates the final grammar across the
five panels.
