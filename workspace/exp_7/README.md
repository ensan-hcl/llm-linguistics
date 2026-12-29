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

## Twenty additional cycles

Rounds 006–025 add 160 distinct examples in 40 fresh sessions. Each round
compares the frozen grammar with a candidate after observation. A candidate
needs more matches on the new panel and zero losses among previously matched
development observations. Each retained extension is then tested for removal
with all development predictions fixed. The original round 005 observations
are excluded from selection. They had already informed the choice of topics.

The new panels scored 76/160 at freeze, 156/160 immediately after their
respective selections, and 158/160 with the final grammar. The original 96
development judgments all match the final grammar. Two retained families
subsume earlier ones. The recipient verb class serves both active and
passive clauses. One adjectival infinitive family serves both ordinary
complementation and extraction. The expanded grammar grew from 764 to 1,304
productions, with 18 active extension families.

The [second transfer panel](rounds/transfer_02/score.json) scored 15/16
with all 16 sentences lexically covered. It tests new combinations of the
constructions and was scored after round 025. The mismatch is the negative
contraction in an existential clause. The starting grammar at `8087dcd`
matched 8/16 with 2/16 sentences lexically covered. The continuation results
are in [continuation.json](continuation.json). Each `decision.json` preserves
the proposal, adoption criterion, and ablation outcome.

## Fifty further cycles

Rounds 026–075 contain 300 new sentences in 100 audited Codex CLI sessions.
The sessions use GPT-6.1 Terra at low effort with the frozen English
judgment prompt. Each panel has three pairs split across two sessions.
The backend is recorded separately from the earlier agent runs.

The frozen predictions matched 148/300 judgments. The final grammar
matched 292/300. Forty-eight of 50 proposals were accepted. A broader
free-choice infinitive hypothesis failed to increase matches, and removing
progressive passive `being` lost matches. Ablation removed five existing
families across existential negation, polarity adverbs, and control.
There are 61 active families and 1,850 expanded productions, up from
18 families and 1,304 productions. Lexical coverage for the new cases
rose from 160/300 at freeze to 296/300 in the final model.

The [third transfer panel](rounds/transfer_03/score.json) matched 13 of
16 independently collected judgments with full lexical coverage. The three
mismatches combine possession with a mass noun, a reflexive with an adjunct,
and an existential contraction with the perfect. The pre-series model
matched 8/16 with 8/16 sentences lexically covered. On the eight sentences
covered by both models, agreement increased from 4/8 to 7/8. The series report
[fifty_cycles.json](fifty_cycles.json) records the frozen grammar, the
committed selection for each round, and the per-round outcomes. At that
point exp7 had 612 distinct sentences and 636 recorded judgments.

The batch runner uses the registered panels in `experiments/panels/`.
It commits the hypothesis and forecast, obtains audited events, and then
evaluates and commits a revision before advancing to the next panel. The third transfer panel was reserved before the last 20 cycles.

## Ten cycles aligned with Japanese constructions

Rounds 076–085 add 80 distinct English sentences in 20 audited Codex CLI
sessions. The [comparison with exp4](japanese_coverage.md) identifies the
Japanese phenomena and the English contrasts used for each round.

The frozen grammar of each round matched 42 of 80 judgments in total and
had lexical coverage for 28 of 80 sentences. The selected grammar matched
all 80 development judgments, with full lexical coverage. Across the 556
prior development judgments, the baseline and final grammars both matched
547, with no losses among the previously matched examples.

All ten proposals were accepted. Removal of any retained family changed
at least one development prediction at the end of the round. Active
families increased from 61 to 71 and expanded productions from 1,850 to
2,099. Exp7 now contains 692 distinct sentences and 716 judgments.
The [series results](parallel_results.json) record scores and revisions.

## Running a round

From the repository root with the project environment installed. Commit
the panel's `cases.json` and grammar before preparing. Commit the frozen
manifest and predictions before obtaining observations.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_7.cycle prepare round_086 --seed 70386
PYTHONPATH=src uv run --no-sync python -m llm_linguistics pending workspace/exp_7/rounds/round_086
PYTHONPATH=src uv run --no-sync python -m workspace.exp_7.cycle score round_086
PYTHONPATH=src uv run --no-sync python -m workspace.exp_7.cycle compare /tmp/exp7-comparison.json
```

Record observations using the repository protocol. The per-round
`score.json` files preserve the immediate comparisons, and
[trajectory.json](trajectory.json) evaluates the final grammar across the
five panels.
