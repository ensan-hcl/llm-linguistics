# exp25 — Incremental trilingual grammar

The fixed reference is the smallest repackaged exp23 grammar from exp24. It uses the same 20,435 English, Japanese and Mandarin language–text pairs and 21,627 judgments. Every candidate keeps the same lexical inventory and uses the same source codec, exact correction encoding and guarded fingerprint encoding as its control.

Each round freezes the incumbent and its predictions for 50 new texts per language. The 150 singleton Terra judgments are then collected in fresh sessions and audited. From round four, Mandarin name slots use names already in the fixed inventory. The round compares the incumbent with compact shared slot profiles, restrictions and language-specific rules. It selects by cumulative exact-correction MDL and reports the fixed-corpus MDL, prerepair changes, corrections by language and the frozen predictions on the new texts.

[Fixed reference](reference/report.json) · [Round records](rounds/) · [Results](results.json) · [Frame diagnostics](evaluation/frame_diagnostics.json)

```sh
PYTHONPATH=src uv run python -m workspace.exp_25 --collect --rounds 20
```
