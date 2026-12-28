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

## Scope and limitations of the PoC

The PoC uses GPT-6.1 Terra for practical convenience. To improve reproducibility, future experiments should preferably use open-weight models whose weights, inference environment, and decoding settings can be fixed. The method of eliciting grammaticality judgments also requires explicit methodological standards, including the formulation of prompts and an assessment of the extent to which judgments depend on them.

Minimalism is a guiding principle rather than a fully defined evaluation criterion at this stage. How to measure and compare the complexity of theories, including their lexical knowledge and treatment of exceptions, remains a subject for further research. Individual experiments should specify their criteria for assessing predictive accuracy alongside theoretical complexity.

The PoC focuses on grammaticality judgments as a minimal starting point; this does not define the full scope of LLM Linguistics. Future work may extend to the construction of semantic theories, comparisons of linguistic behavior across LLMs, and comparative studies across human languages. The specific observational targets and theoretical objectives should be defined according to the research question.
