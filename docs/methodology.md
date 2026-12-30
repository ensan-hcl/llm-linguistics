# LLM Linguistics

[日本語](methodology_ja.md)

## Goal

LLM Linguistics is the study of human language as used by large language models.

Its goal is to discover **minimal, executable, and empirically verifiable theories** of their linguistic behavior, rather than to treat LLMs merely as models of human cognition.

## Methodology

### Reproducible introspection

Elicit linguistic judgments directly from the LLM, with no use of external resources, tools, or programs. Repeating the procedure under the same conditions in fresh sessions shows which judgments recur reliably and which vary across sessions. Recording the model used, the prompts, the session settings, and the raw responses lets others inspect the original judgments and repeat the procedure.

### Computationalism

Implement each theory as an executable model that predicts the target LLM’s judgments. Comparing predictions with observations sentence by sentence reveals where the theory accepts or rejects too much and provides concrete counterexamples to guide revision.

### Minimalism

Implementing theories as executable models makes it possible to assess minimality quantitatively. Measure description size on a common scale that includes rules, lexicons, and exceptions, and compare it alongside prediction error on the same observations. This lets us measure how much sharing or removing rules reduces the description and how much predictive accuracy it preserves.

### Empirical validation

Control the properties of the examples for the phenomenon being tested and fix the theory’s predictions in advance. Measuring agreement with LLM judgments on a large, independently held-out dataset lets us compare quantitatively how well each theory generalizes to new examples.

## Research cycle

Begin by collecting judgments on examples and building an initial theory from those observations. Then test the current theory on new examples and revise it in response to what we observe.

```mermaid
flowchart LR
    A[Generate examples and freeze predictions] --> B[Collect and preserve judgments]
    B --> C[Evaluate and analyze counterexamples]
    C --> D[Revise and simplify the theory]
    D --> A
```

Generate examples where the current theory may be wrong or where candidate theories make different predictions. Freeze the predictions for each example before collecting the LLM’s judgments.

Collect the LLM’s judgments under specified conditions and preserve those conditions and the raw responses. Fixing the model and runtime conditions and using deterministic inference and decoding makes it possible to reproduce judgments for the same input. Use the saved observations to evaluate later revisions and other theories.

Compare the frozen predictions with the observations and examine which rules or exceptions each counterexample bears on. Try merging or dropping rules while addressing counterexamples, and evaluate the revised theory against earlier observations as well. The theory can be refined incrementally or rebuilt in a fresh session. Use the revised theory to design the next examples and test whether fewer principles can explain a wider range of phenomena.

## Limitations and outlook

The current PoC examined how well executable theories predict grammaticality judgments collected under specified experimental conditions.

We make no claims of novelty for theory implementations produced using this methodology.

The experiments use GPT-6.1 Terra for practical convenience. Using an open-weight model with fixed weights, inference environment, and decoding settings would make it easier to replicate an experiment under the same conditions. Varying only the prompt can reveal how prompt differences affect judgments and inform criteria for prompt design.

How to measure theory complexity remains an open question. Using the same measures of description size and prediction accuracy within an experiment makes it possible to compare multiple theories. One way to assess brevity and fit together is minimum description length (MDL), which compares the combined length of a theory’s description and the observations encoded under it.

For multilingual models, running the research cycle independently in multiple languages offers a way to identify shared principles that could form part of the **target LLM’s universal grammar (UG)**. Grammars described using shared principles and language-specific settings, rules, lexicons, and exceptions can be compared with independent grammars for each language in terms of description size and prediction error. Freezing the shared principles makes it possible to test whether they can predict judgments in languages held out from their development with few language-specific additions.

Starting from grammaticality judgments, the research can also extend to building semantic theories, comparing linguistic behavior across LLMs, and comparing human languages.
