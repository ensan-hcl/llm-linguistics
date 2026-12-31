# exp23 — English, Japanese and Mandarin

The comparison uses 20,435 language–text pairs and 21,627 saved judgments. It includes the observations through exp16, the additional exp18 and exp19 probes, and the 50 Mandarin cycles of exp22.

| Model | Structural prediction |
| --- | --- |
| Separate | The frozen exp17 English–Japanese analyses and exp22 Mandarin grammar, with corrections refitted on the combined corpus |
| Incremental integration | The original analyses share scope licensing. English and Japanese retain their polarity tests and Mandarin maps its embedded-question constraints to the same licensing operation |
| Replacement control | One compiler for nominal projections, valency, adjuncts, relatives, and clause structure, with language-specific lexical and ordering profiles |
| Replacement with Japanese coverage | Shared grammar for English, Mandarin, and selected simple Japanese clauses. Prior Japanese morphosyntactic constraints cover the remaining Japanese inputs |
| Classifier | Exp12's word, character, and shape features with refitted weights for each of the three languages |

The grammar variants use the same full English lexical archive. The language is supplied along with one text. All scores count the ZIP archive, including executable code and lexical resources, and the residual cost of mixed judgments. All models use the same exact repair codec in the first comparison and the same guarded fingerprint codec in the second. The fingerprint vetoes are verified on the entire observed corpus. Structural accuracy is measured before corrections on unanimous texts.

The incremental integration is checked against the frozen separate archive before repairs on every observed language–text pair. The expanded-rule control serializes all three rule tables of the replacement grammar and checks that decisions are identical, isolating the description cost of the compiler.

[Results](evaluation/results.json) · [Japanese replacement audit](evaluation/japanese_regression.json) · [Executable archives](archives/)

```sh
PYTHONPATH=src uv run python -m workspace.exp_23 compare --output /tmp/exp23
PYTHONPATH=src uv run python -m workspace.exp_23 predict workspace/exp_23/archives/preserved.zip zh '老师把报告看完了。'
```

## Lossless optimization stages

The optimization starts with the frozen incremental integration archive. Each stage is compared with that archive before corrections on all 20,435 observed language–text pairs. It evaluates shared realization templates for syntax and morphology, a full English paradigm recoding, and an alternative representation with shared indexed chart tables. Japanese case, utterance, and polarity constraints remain active.

The size report also compares packaging the same source in a single stream and reusing the lexical dictionary decoder for exact corrections. The untouched preserved analysis is evaluated with the same packaging choices. Selected archives replay both the original structural decisions and the original corrected decisions.

[Optimization results](evaluation/optimization.json) · [Unrepaired stage checkpoints](archives/stages/) · [Selected archives](archives/)

```sh
PYTHONPATH=src uv run python -m workspace.exp_23 optimize workspace/exp_23/archives/stages/*.zip --output /tmp/exp23-optimized
```
