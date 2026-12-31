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
