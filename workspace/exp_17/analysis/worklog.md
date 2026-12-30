# Bilingual grammar work log

## 2026-12-31 JST

The working cutoff is 12:00 JST. The evaluation corpus is the 15,367
distinct texts and 16,559 judgments through exp16. The starting exp17
archive scores 86,693.621 B, including 52.970 bits for mixed judgments,
with 3,117 exact text repairs. The corresponding published exp16 score
is 85,833.621 B. The acceptance thresholds are the published score and
3,117 keys.

| Language | False accepts before exact repairs | False rejects before exact repairs |
| --- | ---: | ---: |
| English | 728 | 1,022 |
| Japanese | 1,289 | 78 |

The initial error sample pointed to local selection dependencies.
English often accepts a missing object or an incorrectly licensed
reflexive or polarity item, and misses some finite complements and
productive inflections. Japanese often accepts an incompatible case or
inflectional sequence. The starting test for a shared account is whether
a dependent can be assigned to a compatible governor in its own clause.
A change must reduce both the scored archive and exact repair inventory.

A lossless coding comparison held the 3,117 repairs fixed. Deflating
the existing repair member takes 39,694 B. Front-coded Shift-JIS-2004
with bzip2 takes 34,685 B. Encoding the two languages separately took
34,353 B before the extra members and decoder changes. The shared
decoder already supports the smaller single-member representation.
This is an auxiliary size saving. It leaves the repair count and all
theory outputs the same.

### First structural checkpoint

The same compiled English noun phrase now admits genitive determiners
and predicts number from the head, with a separate plural-name reading.
Nominal focus and existential predication use explicit phrase
productions. The name list comes from word types capitalized outside
sentence-initial position twice or more in the observed English
corpus. It is included in the archive.

Operator licensing uses a common set of clause environments. English
`ever` and free-choice or polarity `any` readings and Japanese
wh-plus-`mo`, `shika`, and negative adverbs select different
compatible environments. The directional tests differ because Japanese
negative inflection follows the dependent. A common role-capacity
frame checks whether a lexical predicate has its core complement and
whether an otherwise unlicensed second object or goal would have to
occupy the same slot. Japanese motion-path objects can occupy a path
slot. Uncertain attachment contexts keep the base grammar's judgment.

| Trial | MDL (B) | Repairs | English repairs | Japanese repairs |
| --- | ---: | ---: | ---: | ---: |
| English noun phrases and focus | 80,221.621 | 2,917 | 1,550 | 1,367 |
| English changes with name lexicon | 80,751.621 | 2,864 | 1,497 | 1,367 |
| With bilingual polarity | 81,480.621 | 2,776 | 1,458 | 1,318 |
| With bilingual argument frames | 83,617.621 | 2,700 | 1,419 | 1,281 |
| Formatted checkpoint | 83,753.621 | 2,700 | 1,419 | 1,281 |

The full archive verification compares with exp16 before and after the
exact repairs. At the surface-grammar layer, 596 old errors disappear
and 179 appear. At the structural layer, before inherited surface
patterns, 653 old errors disappear and 198 appear. All consistent
observations still reproduce after the exact repairs. The mixed cost is
included in every size. The measurements are on the fitting corpus.

### Surface rule ablation

Re-scoring the inherited overrides against the new grammar removed five
English rules. Some granted blanket acceptance to phrases ending in
`about` or `people`; the grammar now handles enough of those contexts to
outperform the override. Removing all five made 23 exact repairs
unnecessary and introduced 11. The fitted archive scores 83,543.621 B
with 2,688 exact repairs. Its structural predictions are unchanged.
