# LLM Linguistics

- Follow the research principles in [docs/methodology.md](docs/methodology.md).

- Keep reusable collection, persistence and evaluation in `src/llm_linguistics/`; keep experimental designs and executable theories in `workspace/exp_N/`.
- Keep experiment code independent. Do not import code from another experiment or inherit its theory. Copy needed experiment-specific code into the new experiment. Use `src/llm_linguistics/` for generic infrastructure and treat prior observations as comparison data.
- A respondent is an observation subject, not a research assistant. For agent runs, spawn a fresh agent for every pending request with `fork_turns="none"`, the manifest's exact model and reasoning effort, and only the request's prompt as its task. Never supply labels, predictions, experiment files or previous responses.
- The respondent must not use tools, programs, external resources, or other agents. Inspect the response transcript and record it only if no such use occurred. Do not substitute a model or silently repair a response.
- Preserve each completed run and its exact prompt/response data. Use a new run directory for changed conditions, backends or replicates. An observation is a model judgment, not human gold.
- Use `uv`, `ruff`, `ty` and `pytest`. Keep development history in commits.
