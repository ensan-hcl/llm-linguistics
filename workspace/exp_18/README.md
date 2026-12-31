# Bilingual construction grammar

Exp18 relates surface constructions to their functions. Resultatives
link an affected argument to an endpoint state or location. English
uses an adjectival endpoint or a locative slot. Japanese uses the
`く` and `に` forms and distinguishes change from caused change.
English result clauses also project the consequence of a gradable
state. Clefts identify an argument of their source clause and share its
nominal and case projections.

The model is self-contained. The evaluator uses the frozen exp17 archive
and the observations through exp16. It refits individual text repairs
and compares ordinary ZIP, matching encodings, and a common lexical
restriction. Construction contributions are measured by removing one
family from the exp18 model at a time, before exact repairs.

```sh
PYTHONPATH=src uv run python -m workspace.exp_18 compare
PYTHONPATH=src uv run python -m workspace.exp_18 holdout freeze
PYTHONPATH=src uv run python -m workspace.exp_18 holdout score
```

The 16 paired probes and their 32 individual Terra responses are in
[observations](observations/). Ten resultative pairs use verb stems
absent from the fitting corpus. English entries in those families were
also withdrawn from both lexicons before freezing. The same models
were evaluated with and without each new construction family. The
Terra responses use the original singleton protocol and are excluded
from the fitted repairs and MDL.

[Results](evaluation/results.json) report the corpus comparison and
holdout scores by construction and language.
