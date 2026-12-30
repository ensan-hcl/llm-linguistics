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

[Closed-vocabulary results and fingerprints](results.json) record the
original exp9 snapshot at commit `5e67f2c`.

## Expanded vocabulary

Each vocabulary expansion uses the sentence texts from one additional
500-sentence panel.
The builder reads the manifests and lexical sources.
It uses WordNet for English lexical categories and verb frames, UniMorph
for English inflections, SudachiDict for Japanese segmentation and
lexical categories, and JMdict for Japanese verb transitivity. The tables
include attested English proper names and Japanese derived nouns and verbs.
The grammar ZIP includes both tables and the loader. The closed profile remains available through
`Grammar(language, "closed")`.

The expansion reports compare adjacent versions. Panel scores use error
rates from the preceding observations. The full-corpus scores include the
grammar, lexicon, and judgment coding costs.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_9.vocabulary_report --third-expansion

PYTHONPATH=src uv run --with sudachipy==0.7.0 --with sudachidict-small==20261015 \
  python -m workspace.exp_9.build_vocabulary WORDNET_DICT UNIMORPH_ENG JMDICT_GZIP \
  --include-third-panel --output /tmp/exp9-vocabulary-rebuilt
```

[First expansion results](vocabulary_results.json) ·
[Second expansion results](second_expansion_results.json) ·
[Third expansion results](third_expansion_results.json) ·
[Lexical sources and licenses](../../docs/third-party.md)

## Independent vocabulary evaluation

The second panel drew 250 new sentences per language from the same source
snapshots. It compared the closed and first expansion bundles, with
predictions frozen before collection and error rates fixed from the
original 5,199 observations.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_9.heldout_report
```

[Frozen predictions](heldout/predictions.json) ·
[Independent panel results](heldout/results.json)

The third panel compared the first and second expansions, frozen before
collection and calibrated on the preceding 5,699 judgments. Its sentence
texts then entered the third vocabulary expansion.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_9.heldout_report --panel 3
```

[Frozen third-panel predictions](heldout_3/predictions.json) ·
[Third-panel results](heldout_3/results.json)

## Repaired binary theories

Each theory returns one binary judgment from the sentence text. The ZIP
includes rules that flip its answer on specific texts so it matches every
unanimous observation. For each text with mixed judgments, add
`-log2(1 - abs(T(text) - p))` bits, where `p` is its observed acceptance rate.
The ZIP and this residual cost form the reported total. With the number of
trials `n` given, this is a count code up to the common
`log2((n + 1) / 2)` bits per text.

```sh
PYTHONPATH=src uv run --no-sync python -m workspace.exp_9.exact_query_report
```

[Exact recovery results](exact_query_results.json)
