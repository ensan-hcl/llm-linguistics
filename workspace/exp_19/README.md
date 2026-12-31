# Grammaticality as resistance to repair

Exp19 treats grammaticality as a stability test. A sentence activates
local cues in its written and abstract forms. A competing form changes
one cue, such as an auxiliary, a demonstrative, a reflexive, or a case
particle. The model measures the strongest gain available to one of
these competitors and uses it to lower the score of the input.

For cue support \(S\) and local gains \(g_e\) for available edits,
the acceptance score is \(4S - \lambda\max(0,\max_e g_e - \tau)\).
An edit changes only the windows that touch its position. The model
can require the written and abstract cues to support the same edit.

The learner derives local associations from judgments and from observed
pairs one insertion, deletion, or substitution apart. It records short,
repeated contexts with quantized weights. The two languages use the same
competition procedure, with inventories appropriate to their surface
forms. English uses word and shape streams. Japanese uses characters and
scripts. Each query receives only its own text. The MDL also charges for
executable code, fitted weights, and independent exact text corrections.

Related experiments have studied recovery from noisy signals and
interference from locally coherent analyses. Exp19 uses the relative
strength of repairs as a hypothesis about the judgment process itself.
It predicts that selectively priming a plausible rival form should lower
ratings of the original, with its words and frequency held fixed. The
experiment here measures Terra judgments. [Gibson et al. (2013)](https://pubmed.ncbi.nlm.nih.gov/23637344/) ·
[Tabor et al. (2004)](https://doi.org/10.1016/j.jml.2004.01.001)

## Results

The compact model saves description length at the cost of more residual
errors. Removing the competition term from the same model loses 11
correct answers on the fitting corpus and two on the fresh probes.
Removing the associated code as well produces a slightly shorter archive.
Some reported repairs identify the wrong locus even when the binary
decision is right. Judgment and repair localization call for separate
evaluation.

[Cost and accuracy report](evaluation/results.json) ·
[Frozen probes and Terra responses](observations/probe_01/)

```sh
PYTHONPATH=src uv run python -m workspace.exp_19 train --profile compact
PYTHONPATH=src uv run python -m workspace.exp_19 compare --fit
PYTHONPATH=src uv run python -m workspace.exp_19 probe score
PYTHONPATH=src uv run python -m workspace.exp_19 inspect 'A violinist checked the hinge.'
```
