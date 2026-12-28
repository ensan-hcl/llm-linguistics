# LLM Linguistics

Executable, testable and minimal theories of the linguistic behavior of LLMs.

[Goals and methodology](docs/methodology.md) · [日本語](docs/methodology_ja.md)

The observation is a model's introspective grammaticality judgment, not a human
gold label. The observer must not use tools, programs or external resources.
Theories are executable sentence-to-probability functions; experimental code may
use arbitrary computational methods.

## Workflow

```sh
uv sync
uv run llm-linguistics prepare workspace/exp_1/items.json workspace/exp_1/runs/replicate --repeats 3
uv run llm-linguistics pending workspace/exp_1/runs/replicate
```

Each pending request contains the exact prompt to send to a fresh GPT-6.1 Terra
agent (default model: `gpt-6.1-terra`, effort: `low`). Use no inherited
conversation, provide only the prompt, and verify no tools were used. Import its
unmodified JSON response, with an agent/session reference:

```sh
uv run llm-linguistics record workspace/exp_1/runs/replicate r000001 response.json --source-id AGENT_ID
uv run llm-linguistics evaluate workspace/exp_1/runs/replicate workspace/exp_1/predictions.json
```

Alternatively, prepare a separate run with `--backend codex`, then run
`uv run llm-linguistics collect RUN --workers 4`. This requires a working,
authenticated Codex CLI with the requested model. It starts a new ephemeral,
read-only process per request, disables web search, memory and subagents,
and rejects unexpected or tool-use events. Its event-based audit and the
agent operator's transcript-based audit are distinct. No model fallback is
implemented. CLI live access is not yet verified.

The default is one sentence per request; `--batch-size` deliberately changes
the observation context. Sampling seeds determine ordering, not model decoding.
A manifest freezes the exact prompts, requested model, settings and items.
Observations preserve the raw answer, parsed judgments and source reference.
Incomplete runs cannot be evaluated unless explicitly requested. Scores weight
sentences equally, not the number of repeated observations per sentence.
Residual bits are the negative log-likelihood under a conditional-independence
assumption, summed over judgments. Zero-probability observations make that cost
infinite (JSON null). Supply explicit theory code lengths with
`--description-bits lengths.json` to compare two-part description lengths;
no universal encoding or complexity measure is assumed.

## Experiments

- `workspace/exp_1/`: controlled English subject–verb agreement; tests head
  agreement against nearest-noun agreement. Includes a 24-item batch pilot
  from GPT-6.1 Terra, not 24 independent sessions.
- `workspace/exp_2/`: Japanese grammaticality, 100 positive/negative
  pairs across ten phenomena; compositional morphology and chart recognition
  with case/polarity ablations. A separate 40-sentence transfer diagnostic uses
  predictions frozen before observation.

Generate a new Japanese collection run and freeze theory predictions:

```sh
uv run python -m workspace.exp_2.design --output workspace/exp_2/runs/replicate
uv run python -m workspace.exp_2.analyze --run workspace/exp_2/runs/replicate --predict-only
uv run llm-linguistics pending workspace/exp_2/runs/replicate
```

After recording all judgments, run the same analysis command without
`--predict-only`. Recorded judgments and predictions are never overwritten.

To generate a fresh copy of the experimental inputs, run
`uv run python workspace/exp_1/design.py --output NEW_DIRECTORY`.
The core has no runtime dependencies, so `PYTHONPATH=src python -m llm_linguistics`
also works with Python 3.12+ if package installation is unavailable.

The model weights, server-side system instructions and sampling implementation
are not controlled by this repository.

```sh
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```
