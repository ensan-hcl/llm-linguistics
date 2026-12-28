# LLM Linguistics

[日本語](methodology_ja.md)

## Goal

LLM Linguistics is the study of human language as used by large language models.

Its goal is to discover **minimal, executable, and empirically verifiable theories** of their linguistic behavior, rather than to treat LLMs merely as models of human cognition.

## Methodology

- **Introspection:** Obtain linguistic judgments directly from LLMs, without external resources, tools, or programs.
- **Reproducibility:** Preserve experimental conditions and raw observations. Use fresh sessions and repeated sampling.
- **Computationalism:** Every theory must be implemented as an executable model capable of predicting linguistic behavior.
- **Minimalism:** Seek the simplest theory that explains the observations, including its rules and exceptions.
- **Empirical validation:** Evaluate theories quantitatively on large, independently held-out datasets.

## Research cycle

```mermaid
flowchart LR
    A[Generate cases] --> B[Collect judgments]
    B --> C[Construct theories]
    C --> D[Evaluate and analyze counterexamples]
    D --> A
```

Observations accumulate, but theories are disposable. Theories may be incrementally refined or reconstructed from scratch in fresh sessions.

The ultimate objective is to discover the smallest set of principles from which the widest range of linguistic phenomena can be derived.
