# Sequential MDL for bilingual judgments

Exp15 adapts the exp14 grammar by sharing recurring sentence corrections.
It selects a structural candidate by exact training MDL and compares it
with literal grammar repairs, an indexed bit table, and a classifier with
fingerprint repairs. All four use the same training observations.

Each cycle freezes the candidate ZIPs, samples 50 unseen BLiMP sentences
and 50 unseen JCoLA sentences, and freezes predictions. GPT-6.1 Terra
answers one sentence per fresh session at low effort. The initial training
data includes all 120 audited diagnostic candidates and their judgments.

The cycle score combines the frozen training MDL and the executable ZIP
increase needed to correct the new judgments by sentence text. Training
MDL includes the ZIP and the existing mixed-observation cost. Test
corrections only affect their exact sentence keys. The judgments enter
training after scoring.

[Protocol](protocol.json) · [Results](results.json) · [Rounds](rounds/) ·
[Final training fit](final/frozen.json)

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_15.cycle BLiMP.zip in_domain_train-v1.0.json
```

Source snapshots and attribution are the same as for the
[exp9 panels](../exp_9/README.md). The command resumes from saved judgments.
