# English and Japanese in one grammar compiler

Exp8 reimplements the final exp7 English and exp5 Japanese models. Both use
finite feature templates, a common predicate frame, recursive modification
and coordination, and one lexical segmentation and chart recognition path.
A predicate frame places the predicate before its dependents in English and
after them in Japanese. English agreement and inversion and Japanese case
sequences and inflection supply language-specific rules to that compiler.

Grammar sections can name finite feature domains for expansion. Inside a
section, `HEAD -> ...` gives a fixed order, and `HEAD => predicate / dependents`
uses the language's predicate order. The English description consolidates the
families selected by exp7's experiments into the final grammar.

| Measure | Exp5 and exp7 | Exp8 |
| --- | ---: | ---: |
| Grammar source and lexical data, bytes | 97,295 | 74,485 |
| Grammar source and lexical data, lines | 3,027 | 2,312 |
| English productions | 2,099 | 2,091 |
| Japanese productions | 3,963 | 3,963 |

Source totals include the local compiler, grammar descriptions and
lexicons. Evaluation, tests and the generic chart recognizer are outside the
count. The English production difference is eight rules under four
unreachable auxiliary tails.

The root-reachable productions and lexical entries match the original
models. Acceptance and lexical coverage also match on all 692 English
sentences and 2,579 Japanese sentences. The Japanese observations are those
used by exp5. [Corpus scores and fingerprints](comparison.json) record
the exact comparison.

```python
from workspace.exp_8.grammar import grammar

grammar("en").accepts("The teacher gave the intern a manuscript.")
grammar("ja").accepts("先生が学生に本を渡した。")
```

From the repository root, replay the comparisons against the saved corpora.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_8.evaluate en workspace/exp_7/rounds --check
PYTHONPATH=src uv run --no-sync python -m workspace.exp_8.evaluate ja workspace/exp_4 --check
```

## Lossless MDL comparison

The score is the size of the theory ZIP plus the size of the compressed
correction mask. The ZIP includes grammar files, lexicons, morphology,
implementation code, and entry points. Each file is compressed with
Deflate at level 9. The baseline ZIP contains both independent language
packages. Modules that mix rules, vocabulary, and implementation are charged
as code. The shared Python runtime, repository recognition code, and ordered
example slots from the run manifests are given to the decoder.

Each set bit in the mask flips one grammar prediction. The mask is packed
into bytes and compressed with zlib at level 9. Slots follow manifest path,
request and item order, including repeated judgments. The comparison runs
each theory from its extracted ZIP and verifies that applying the mask
recovers every saved Boolean judgment. The direct baseline packs and compresses
the judgments themselves with the same codec and has a zero-byte theory cost.
[Results](mdl_comparison.json).

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.compare_mdl --bundles /tmp/mdl-bundles
PYTHONPATH=src uv run --no-sync python -m workspace.compare_mdl --decode \
  /tmp/mdl-bundles/exp8.zip /tmp/mdl-bundles/exp8.xor.zlib
```
