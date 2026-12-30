# Compact bilingual grammar and sentence-only MDL

Japanese argument frames use states for the remaining nominative slots, an
available object, and the position of the first indexed negative-polarity
item. English inflection stores each exceptional form separately and derives
the regular forms by default. Agreement, existential, and nominal patterns
use the same rule-template compiler. The exp8 and exp9 ZIPs charge their own
grammar, lexicon, code, entry points, and ZIP overhead.

## Sentence-only scoring

Each model assigns a probability using the language and text of a single
sentence. The score is the serialized model size in bits plus the sum of
the negative binary log probabilities of the observed judgments. An
arithmetic-coded stream verifies exact recovery. Stream padding is reported
separately from the per-query score.

The dictionary stores every distinct language/text key and its empirical
acceptance fraction in compressed JSON. A conflicting repeat has a
probability between zero and one, so it contributes answer bits. The
grammar models store two counts per language for their symmetric error
rates, with half-count smoothing. These counts add 16 bytes to each
archive. The one-bit baseline gives both outcomes probability one half
for every sentence.

## Additional observations

The English panel is sampled from BLiMP and the Japanese panel from the
JCoLA in-domain training split. Each is a fixed-seed sample of 250 unique
sentences after excluding earlier examples. Sampling used the source
texts without their labels. The manifest records 25 fresh batches of
10 sentences per language, each judged by GPT-6.1 Terra at low effort.
Exp8 predictions were saved before collection. Source versions and
licenses are recorded in each panel's provenance and the
[third-party notices](../../docs/third-party.md).

The batch comparison separately measures the earlier zlib code for
the judgment vector and the cost of sending ordered example slots as
compressed JSON. The same example payload can be added to any batch
method that assumes that ordering.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_9.report
```

[Results and fingerprints](results.json)
