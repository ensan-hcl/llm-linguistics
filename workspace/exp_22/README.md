# exp22 — Standard Mandarin

An independent grammar of contemporary Standard Mandarin (Putonghua). Each cycle freezes predictions on 100 new texts from 50 contrastive pairs. Sampling favors disagreements between grammar variants and the constructions where the preceding round overaccepted or underaccepted. The paired sides are diagnostics and carry no answer labels.

The collection uses GPT-6.1 Terra at low effort, with one sentence per fresh Codex session and the repository's tool-use audit. From cycle 3, the prompt IDs are opaque and pair identities are stored outside the prompt. After collecting the batch, the cycle compares changes to basic syntax against retaining the previous grammar with refitted exact-text corrections. The shortest archive supplies the grammar for the following round. Only the selected productions are compiled into each archive. Starting with the cycle 17 fit, the candidate set includes classifier ellipsis, event location, and other hypotheses motivated by early errors. Starting with cycle 18, the sample includes additional interactions between the original constructions. Starting with the cycle 23 fit, the model also tests shared modifiers in matrix and relative clauses and activity constraints on duration phrases. Starting with the cycle 43 fit, the polar-question candidate distinguishes matrix A-not-A questions from embedded alternatives. The ZIP includes executable code, lexical categories, selected rules, and exact-text corrections. The generic chart parser is shared.

- [Protocol](protocol.json)
- [Final comparison](final.json) · [Final grammar archive](rounds/50/after.zip)
- [Results by cycle](results.json)
- [Frozen predictions, judgments, and grammar archives](rounds/)

```sh
PYTHONPATH=src uv run python -m workspace.exp_22.cycle
PYTHONPATH=src uv run python -m workspace.exp_22 '老师把那封信看完了。'
```
