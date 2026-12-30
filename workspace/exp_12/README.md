# Fingerprint-guarded repairs

A compact bilingual classifier assigns a binary judgment from character,
word, and word-shape features. A fingerprint table recognizes texts whose
judgment needs to be flipped. Literal vetoes protect observed texts from
accidental fingerprint matches. The model answers other texts with its
classifier when the fingerprint lookup misses.

Training uses the existing exp1–9 observations. The model is frozen before
the diagnostic gate is authored. [Compression results](results.json)

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_12.experiment
```
