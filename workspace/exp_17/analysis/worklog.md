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
Each adopted checkpoint must clear both exp16 thresholds.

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
`about` or `people`. The grammar handles enough of those contexts to
outperform the override. Removing all five made 23 exact repairs
unnecessary and introduced 11. The fitted archive scores 83,543.621 B
with 2,688 exact repairs. Its structural predictions are unchanged.

### Clause type and predicate projection trials

Allowing an interrogative determiner inside a noun phrase in a
punctuated English question accounts for echo questions such as
`Victoria has thought about whose glove?`. Subject–auxiliary inversion
and object-gap questions still use their existing clause rules. On
the full corpus this change makes 34 exact repairs unnecessary and
creates none. The checked-in checkpoint is 83,345.621 B with 2,654
repairs.

These alternatives start from the 83,543.621 B checkpoint
before echo questions.

| Trial | MDL (B) | Repairs |
| --- | ---: | ---: |
| Echo questions plus typed English interrogative complements | 83,614.621 | 2,646 |
| Add Japanese attachment and nominal-clause checks | 83,958.621 | 2,635 |
| Scoped existential associates, including subject and object raising | 83,981.621 | 2,625 |
| Echo questions plus generated Japanese paradigms and intransitive frames | 85,598.847 | 2,667 |

The existential projection handles agreement with a lower nominal
associate across finite auxiliaries and infinitival raising, and
licenses weak quantified associates. It also rejects eight negated
strong-quantifier existentials that received positive observations.
The trial with generated Japanese paradigms confuses some compound
and light-verb boundaries with inflectional boundaries. For example,
a suffix search rejected `期待した` while attempting to block
an incorrect past of `待つ`. An intransitive-frame trial also
confused the arguments of the clauses in `ジョンの試験を受けた日に雨が降った。`.
These trials are evidence for representing the boundary before widening
the morphology or case checks.

### Nominal features and predicate projection checkpoint

A shared nominal feature mask now constrains referential dependencies.
English reflexives use the local subject's person, number, and known
referent type. Japanese classifiers check the noun they quantify. A
floating classifier can attach to a compatible nominal earlier in the
same clause, even across a different overt argument. For instance,
`本を学生が2冊買った。` can attach the volume counter to `本`.
The previous nearest-noun variant rejected four such scrambling cases
and one genitive possessor. A person counter before `の` can introduce
a possessor with its own counted head.

English existential raising preserves the number of the nominal
associate through the infinitival complement and the higher finite
auxiliary. The same associate grammar accounts for elementary
existentials and the contrast between strong and weak quantifiers.
Four corpus judgments still accept a mismatched English reflexive
under the grammatical account, and the existential trials found eight
accepted negated strong-quantifier examples. Those observations retain
their exact corrections where needed.

The English lexical table was repacked with bzip2 using the existing
front-coded format. Its outer ZIP contribution fell from 34,983 to
32,651 B, and decoding produced the same complete word-to-category
mapping. This 2,332 B reduction leaves nominal and existential
structure within the original description budget.

| Checkpoint | MDL (B) | Exact repairs |
| --- | ---: | ---: |
| Published exp16 | 85,833.621 | 3,117 |
| Exp17 with nominal features and existential raising | 83,884.621 | 2,517 |

On the same fitting data, structural errors fell from 3,638 to 2,987.
Before exact repairs, the candidate removes 771 old errors and
introduces 171. The final archive reproduces all unanimous judgments
and preserves the exp16 binary outputs on mixed judgments. The
phenomenon report records changes against the same corpus, including
English reflexive gender agreement (41 to 21 errors), existential
subject raising (31 to 13), and Japanese JCoLA overall (435 to 423).
The anchored Japanese paradigm trial avoided the earlier false
matches inside `期待した` and recovered 17 net cases, but still cost
about 2.1 kB and misread the causative `帰した` and one request
ending in `ください`. The trial is retained for comparison.

### Embedded clauses and open argument positions

English questions and relative clauses can propagate one open
argument through selected finite complements. A closed adjunct can
follow an independently licensed gap. A stranded preposition can
provide the gap for a predicate that lacks a direct-object slot.
For example, the embedded clause in `Which memo did the reviewer say
the intern checked?` can discharge a direct-object dependency.
The corresponding `slept` clause has only an intransitive reading here.

Japanese now distinguishes clear subordinate clause linkers from
punctuation within a constituent. The normal scope check preserves
the negative marker on the embedded predicate instead of
consuming it as part of the boundary. Both the case frame and
floating-classifier lookup use the refined clause boundaries.
The tested rougher boundary cut consumed the negative in examples
such as `誰も自分を愛していないこと` and misread the nominalized
modal construction in `何も食べることができなかった`.

The verified model at this step scores 84,665.621 B with 2,486
repairs. In the direct trial against the previous checkpoint, scoped
extraction alone reached 2,495 repairs, and the Japanese boundary
revision brought the trial to 2,485 before final cleanup. Against
exp16, the checked-in model removes 797 pre-repair errors and
introduces 166. The unchanged final predictions are verified over
all 15,367 texts.

### Japanese predicate types and matrix licensing

Known Japanese property predicates now use two inflectional classes.
Their nominal modifiers select different forms, and an ordinary
property predicate cannot discharge a direct object. For example,
`この家が窓を白い。` requires a repair under a permissive
predicate analysis, while its nominative counterpart has a legal
property frame. The broad first trial also excluded legitimate
nominal uses such as `遠くの山` and `多くの人`. The scoped
trial recovers 30 observations without changing any unanimous
judgment the preceding model predicted correctly.

A Japanese causative no longer treats an overt path as an exemption
from two accusatives in the same clause. This recovers two stored
contrasts such as `先生が花子を橋を渡らせた。`. The English
causative surface check recovered no further observations and was
discarded. For polarity, the presence of an overt embedded subject
preserves a possible matrix reading for a preceding wh-plus-`mo`
phrase. Blanket transparency across nominalized clauses was rejected
because it licensed an embedded polarity item in an otherwise
unlicensed clause.

The combined archive scores 85,454.621 B with 2,453 corrections.
This trades 789 B over the preceding checkpoint for 33 fewer
corrections. Against the published exp16 model, it saves 379 B and
664 corrections. The 829 recovered and 165 newly mispredicted cases
are counted before exact repairs. Re-executing the archive restores
every unanimous judgment.

### Matched source packing

The source modules remain separate in the working tree. An
alternative archive compresses the package's source modules together
and instantiates them with a small bundled loader. The loader,
lexicons, and exact repairs are included in both scores. Applying the
same packer to the published exp16 archive gives the following results.

| Archive | Separate source members (B) | Bundled source (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 84,757.621 | 3,117 |
| Exp17 | 85,454.621 | 80,745.621 | 2,453 |

Both archives were executed on all 15,367 texts in each form and
produced identical predictions before and after repacking. The
matched bundle comparison saves 4,012 B at the same 664-repair
reduction. The source-file comparison and original exp16 archive
remain the historical comparison. The bundle adds no grammar rules.

### Quantifier heads, selected passives, and paradigm storage

The quantifier phrase is available in ordinary noun phrases and
existential associates. Its nominal head still determines number.
A quantifier in a later conjunct may stand for an overt nominal
projection from an earlier conjunct. A bare quantifier is licensed
at a phrase boundary, so it cannot absorb a following adjective.
The isolated ellipsis trial removes 22 exact repairs and adds none.

In English passives, verbs with a selected oblique can promote that
argument only when the governing preposition remains overt. The
isolated prepositional-passive trial removes 24 repairs and adds
none. The shared structural comparison counts regular agreement,
passive argument realization, and quantification before the
exact corrections are applied. Three inherited surface overrides
were deleted as these projections became available.

The English word table now encodes absent inflections on the
paradigm root. Replacing (2,511) word records with paradigm flags
reduces the table's ZIP contribution by 1,946 B and exactly
preserves the expanded mapping of words to syntactic categories.
No archive loader change is required for that lexical representation.

| Comparison | Exp16 MDL (B) | Exp17 MDL (B) |
| --- | ---: | ---: |
| Original separate source archives | 85,833.621 | 82,886.621 |
| Bundled sources | 84,757.621 | 78,049.621 |
| Bundled sources with matched lexicon and repair encodings | 75,471.621 | 78,049.621 |

The ordinary archive is 2,947 B shorter than the published exp16
reference. With both lexical and repair encoding improvements
given to exp16, exp17 still costs 2,578 B more. Exp17 needs 2,356
exact repairs, 761 fewer than exp16, under every packaging scheme.
The structural layer removes 1,181 old errors and introduces 171.
All packing comparisons reproduce each model's 15,367 binary
predictions exactly.

The independent Japanese character-chart trial with scoped
nominatives made 22 corrections unnecessary and added 10, but
cost roughly 3.5 kB in the separate archive. Treating all locative
heads alike blocked paths such as `浜辺を歩く`. A uniform limit on
nominatives blocked affected-possessor constructions
such as `母が足が止まった`. That chart remains a trial.

### Clausal subjects, clefts, and lexical attributes

English auxiliary projection now uses one table for the complement
selected by each auxiliary. The same specifications generate
ordinary, interrogative, and gapped predicate forms. Inversion with
a prefixed negator requires a contracted auxiliary. Ordinary
post-subject negation can use the full form. The separate
inversion trial recovered 32 observations and introduced two
errors before exact repairs.

A genitive can provide the understood subject of a nominalized
progressive clause. Such a clause takes the singular subject slot
in an English root, while its own arguments remain inside it.
The same referent compatibility used for local reflexives now
checks reflexives reconstructed at a gap in a cleft. The isolated
cleft trial recovered 28 observations and introduced four errors.

The tested local frames for Japanese perception and reciprocal
predicates exclude a direct accusative. Ordinary event
predicates license one local nominative, with affected body-part
and possessor readings kept open. A body-part expression fills a result slot under these predicates. These
local checks recovered 22 observations with no new unanimous
errors in their combined trial.

Attested English names and their referent features use the same
packed lexical entries as other syntactic categories. The merged
representation reproduces the separate dictionaries exactly.
The Japanese property rules replace the old ending check and its
unused list of exceptional adjective stems. These changes also
remove two standalone model files.

| Comparison | Exp16 MDL (B) | Exp17 MDL (B) |
| --- | ---: | ---: |
| Separate archive members | 85,833.621 | 82,313.819 |
| Bundled with matched encodings | 75,471.621 | 77,376.819 |

The checkpoint needs 2,270 exact repairs, 847 fewer than exp16.
Before literal repairs, 1,040 old errors disappear and 193 appear.
All unanimous judgments reproduce after fitting. The binary
prediction changes on one text with mixed observations and the
mixed-judgment charge increases by 1.585 bits.

### Compact and high-coverage candidates

Re-encoding the earlier checkpoints measured how much the
stronger grammar spends on additional coverage.
Bilingual polarity and argument frames plus echo questions reached
75,807.621 B with 2,654 repairs. The later additions improve
coverage, but the bundled source increase can exceed the saved
repair bytes.

The compact branch starts from those bilingual rules and retains
contracted inversion, quantifier projection and ellipsis, lexical
passive slots, and the refined Japanese licensing boundaries. It
uses the same observation corpus and the same matched encodings.

| Model | Original archive MDL (B) | Matched MDL (B) | Repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact exp17, c5368875 | 78,779.621 | 75,131.621 | 2,541 |
| High-coverage exp17, 8e9001d2 | 82,313.819 | 77,376.819 | 2,270 |

The compact candidate clears both limits even when exp16 receives
the same encodings. The high-coverage candidate accounts for 271
more unanimous cases before exact repair. Full replay also
reproduced all 50 historical exp16 cycles and 5,000 judgments.

### Auxiliary scope and case boundaries

The English polarity analysis now stops at an outer finite
`have` and separates a relative phrase's restrictive operator
from the main clause. The syntactic negative-inversion production
also uses the same ordinary question projection. Japanese
minimizers can be licensed by the negative of an experiential
nominalized clause. This retains `一度も海外へ行ったことがない。`
while excluding the corresponding affirmative form.

Two inherited `ever` overrides were eliminated. Path expressions
gain the ordinary preposition reading without losing their
lexical categories. The Japanese particle check distinguishes
repeated `で` from the compositional boundary `までで`.
The unrestricted `とを` filter was rejected because it also
matches the end of `ことを`. The adopted restriction covers
quotative and visibly finite contexts.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 01ba4bbf | 78,583.621 | 74,857.621 | 2,478 |
| High-coverage candidate | 82,172.819 | 77,081.819 | 2,224 |

The high-coverage candidate removes 1,082 old pre-repair errors
and introduces 189. The compact candidate removes 829 and
introduces 190. Both restore all unanimous observations after
exact repairs. Compiling canonical Python source before
bundling was also checked on the preceding checkpoints. It
preserves the predictions and leaves the ordering of the two
candidates and exp16 unchanged.

### Auxiliary attachment and derivations

Japanese auxiliary links require a converb before forms such as
`てから` and a continuative stem before forms such as `ながら`.
Seven inherited English pattern groups were removed after testing
their effect on all observations. Those removals eliminated 25
repairs and introduced 22 before the other changes.

This checkpoint scores 82,108.819 B in the separate archive and
77,003.819 B under matched encodings, with 2,207 exact repairs.
The inspector can display one admitted English derivation or the
Japanese clause segmentation. Its output is outside the archive.
The model-side interface for derivation inspection adds 70 B to
the separately compressed model and leaves its judgments unchanged.

### Lexical categories and reported negation

The parse witness exposed spurious noun readings on English
`have` and `do` forms. The auxiliary forms now retain their
ordinary lexical verb readings and cannot fill a noun slot.
Japanese free-choice `誰でも` and distributive `どこも` no longer
require negative licensing. A negative reporting predicate can
license an embedded wh-expression such as `誰も` in an overtly
quoted complement. The affirmative counterpart still fails.

The separately evaluated changes removed five English and three
Japanese exact repairs. The combined candidate removed 14 and
introduced none. It scores 82,079.819 B in the separate archive and
76,922.819 B under matched encodings, with 2,193 exact repairs.

### Quantified nominals and lexical `have`

`All` and `most` project ordinary quantified nominals and cannot
enter an existential associate as adjectives. The same quantity
projection supplies full or elliptic noun phrases. An overt
antecedent in a preceding conjunct licenses forms such as
`at least as many`. `A few` leaves polarity unchanged. Extending
ellipsis to unrestricted adjectival remnants added 34 errors while
removing 11 in the corresponding trial.

Possessive `have` requires an object or infinitive. The perfect
auxiliary selects a participle. Compound noun spans carry the
head's number and permit removal of inherited phrase overrides.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 83a1d29c | 77,939.621 | 73,962.621 | 2,304 |
| High-coverage candidate | 81,399.819 | 76,094.819 | 2,063 |

Relative to the preceding high-coverage checkpoint, these changes
remove 160 repairs and introduce 30. The full fitted archive
reproduces every unanimous binary judgment.

The finite English complement-role trial removes 40 net repairs at
an added matched cost of 204 B. The Japanese event nominalizer trial
removes nine net repairs relative to its immediate parent, at an
added matched cost of 215 B. The candidate that assigns Japanese
case through adjacent phrase runs removes no net repairs. These
three candidates remain separate from the checkpoint.

### Predicate complements and utterance endings

Ordinary English predicates admit one direct nominal argument.
Lexical frame classes license a second argument, a small predication,
or a finite complement. The same inflection table projects each
frame. This blocks strings such as `The assistant put the label
the box` while licensing `sent the editor a letter` and `saw the
intern reading the book`. Participles can modify noun heads.
Regular verb forms can be available for noun conversion. Both
changes reduce repeated lexical category information.

Japanese explanatory and nominalized endings, questions, and
imperatives now have separate forms. An embedded interrogative
can delimit negative scope. The general utterance rules let us
remove the literal `たの` override. This reduces Japanese exact
repairs by 21. The revised English grammar and lexicon reduce
English exact repairs by 24.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 5e646e57 | 77,551.496 | 73,227.496 | 2,271 |
| High-coverage candidate | 81,186.694 | 75,470.694 | 2,018 |

Both candidates reproduce all unanimous judgments after fitting.
The compact candidate differs from exp16 on one mixed-text
decision. The high-coverage candidate differs on two.
The stricter English interrogative/declarative split introduced
99 repairs while removing 85. An additional experiment with
separate binders for progressive small clauses and infinitival
object control changed none of the exact repair keys. Those
versions added model bytes and were not adopted.

### Japanese suffix selection and nominal agreement

Japanese bare finite forms no longer license a second past suffix.
The purpose linker `ため` keeps its finite complement. Case and
copular attachment rules replaced four substring overrides. These
changes removed 12 Japanese repairs and introduced two.

English multiword named entities can project one nominal. A small
set of organization heads projects inanimate agreement. Seventeen
previously underspecified names gain a reflexive agreement feature
from consensus observations with one recoverable local binder.
The weakest accepted evidence was one matching positive and one
opposite negative, or two opposite negatives with no conflicting
positive. The lexicon accounts for these features in the archive.
This lexical expansion alone removed 28 repairs and added none.
It was fitted and evaluated on the same observations.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, ebd6a339 | 77,444.496 | 73,100.496 | 2,249 |
| High-coverage candidate | 80,949.694 | 75,165.694 | 1,967 |

The high-coverage candidate needs 1,113 Japanese and 854 English
repairs. It removes 53 repairs and introduces two relative to the
previous checkpoint. Both candidates reproduce all unanimous
observations after exact repair.

Reconstructing case at Japanese clefts fixed seven errors at an
extra 277 B under matched encodings. A fuller treatment of English
extraposition decreased repairs by eight at an extra 180 B after
retaining ordinary adjective readings. Adding animacy constraints
to Japanese existential associates removed 16 repairs and
introduced 13. These candidates were left out of this checkpoint.

### Productive lexical morphology and mechanism ablation

Regular `-ly` adverbs are projected from adjective roots. The
English inflection archive now also shares spelling rules for
forms such as `carried` and `dying` and stores a class for bases
that double their final consonant. It recovers the same lexical
entries from the prior compact adverb representation. Refitting
after the adverb projection requires the same exact repairs,
and the mixed-text decisions are unchanged.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 75bc8fed | 76,857.496 | 72,445.496 | 2,249 |
| High-coverage candidate | 80,410.694 | 74,507.694 | 1,967 |

Removing each mechanism in isolation and refitting the literal
repairs gave the following changes. The ablations disable the
mechanism in place. They measure coverage on the observation
corpus.

| Mechanism disabled | Additional English repairs | Additional Japanese repairs |
| --- | ---: | ---: |
| Polarity environments | 268 | 75 |
| Predicate frame guard | 63 | 63 |
| Japanese classifier compatibility | 0 | 30 |
| English reflexive referent features | 77 | 0 |
| English nominal ellipsis | 35 | 0 |
| Japanese utterance mood | 0 | 51 |

The productive comparative trial added 39 repairs net. Moving
the rich Japanese grammar wholesale to the smaller candidate
reduced repairs by 88 and increased matched MDL by 807 B before
this morphology revision.

### Particle stacks and connective forms

Adjacent case and topic markers are checked at lexical boundaries.
Lexical sequences such as `すでに`, `おいでになる`, and
`のんびり` remain licensed. The expanded version also checks
selected adnominal and clause-linking forms. It removes 39 exact
Japanese repairs and introduces none. English pre-repair decisions
are unchanged. The core particle constraint alone removes 30 in
the high-coverage grammar and 31 in the compact grammar.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 425dedfc | 76,690.496 | 72,247.496 | 2,218 |
| High-coverage candidate | 80,492.694 | 74,484.694 | 1,928 |

The broader particle test without lexical boundary checks removed
as many repairs as it introduced. English subject-gap threading
helped two sentences and regressed two. Applying nominal-type
constraints to Japanese existential associates also misclassified
valid readings of `要る` and animate possessions with `ある`.

### Nominal heads and subordinate forms

English noun compounds now project number from the final head
through the general grammar. A fixed list of seven compound
phrases was removed. This saved model bytes and added six
English repairs. Japanese purpose, temporal and conditional
links now select a compatible verb form. This removed thirteen
Japanese repairs without introducing any.

The verified high-coverage archive scores 80,489.694 B in the
separate archive and 74,438.694 B under matched encodings.
It needs 1,921 exact repairs. The existing compact candidate
remains at 72,247.496 B under matched encodings and 2,218 repairs.

The refactored evaluator replayed the 50 original exp16 cycles
and all 5,000 judgments. Derivation profiling then identified
the ordinary prepositional tail of an extraction as a frequent
source of English false accepts. One admitted derivation used
that tail in 49 unanimous rejections and ten unanimous acceptances.

### Direct and prepositional gaps

Lexical frames distinguish direct-object extraction from
preposition stranding. For motion verbs with both readings,
a direct gap still allows ordinary locative adjuncts. Verbs
with an object requirement cannot bypass it inside a progressive
adjunct. Embedded questions also allow a wh determiner to modify
an overt subject nominal.

This removes 40 earlier English repairs and adds four. The
incidental noun reading of a verb such as `disagree` had allowed
the auxiliary `did` to be misread as an ordinary lexical verb
in a malformed question. Restricting nominal conversion for
a small set of verb roots closes that path.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 564e8428 | 76,725.496 | 72,185.496 | 2,192 |
| High-coverage candidate | 80,621.694 | 74,394.694 | 1,885 |

A shorter trial disabled all direct readings for the affected
motion verbs. It had the same repairs on the observation corpus.
The adopted account keeps independently motivated readings such
as `What did the editor run?`.

### Required arguments and reconstructed base forms

English lexical classes distinguish predicates with an obligatory
object from those that can stand alone. The passive projection can
leave the active object unrealized. The table for object control
now also applies to progressive and participial forms, including
`has made the clerk read`. Fourteen existing inflection families
supply uniquely supported base forms. The construction `to work`
continues to take a bare-place reading, while `work` is available as
an ordinary verb.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate, 9b631072 | 76,580.496 | 72,058.496 | 2,184 |
| High-coverage candidate | 80,472.694 | 74,158.694 | 1,857 |

Relative to the previous high-coverage model, the combined
revision removes 45 repairs and adds 17. Japanese decisions
are unchanged. Inducing roots independently from each inflected
word produced spurious stems when multiple spellings led to the
same output. Requiring unique support preserved the coverage gain
and shortened the lexicon instead of expanding it.

### Case at quotation boundaries

A closed quotation introduces a quoted complement. The matrix
case immediately after it must therefore belong to a quotation
construction. Stacking dative case after quotative `と`, or an
extra quotative `と` after accusative `を`, fails that check.
The rule still allows `「本を読んで」と言った` and does not constrain
dative arguments in the matrix clause.

The revised high-coverage model needs 1,852 exact repairs, five
fewer, with no new repairs. Matched MDL is 74,118.694 B and the
separate archive measures 80,449.694 B. Adding an animate
existential restriction and detailed resultative or potential
case constraints recovered some additional texts but increased
MDL. A chart-wide English polarity feature recovered two examples
where a relative clause incorrectly licensed matrix `any`, at a
cost of about 296 B. These proposals were kept separate.

### Shared auxiliaries in coordinated questions

An inverted auxiliary selects one verbal form across coordinated
clauses while the wh phrase binds a slot in each clause. For
example, `has the editor read and the assistant checked` takes
participles in both clauses. The second subject has its own
nominal features. Requiring a separate finite predicate in the
second clause had excluded this construction.

| Model | Separate archive MDL (B) | Matched MDL (B) | Exact repairs |
| --- | ---: | ---: | ---: |
| Exp16 | 85,833.621 | 75,471.621 | 3,117 |
| Compact candidate | 76,425.496 | 71,882.496 | 2,167 |
| High-coverage candidate | 80,308.694 | 73,968.694 | 1,834 |

The high-coverage variant removes 20 English repairs and adds
2. The compact variant removes 19 and adds 2. Coordinating every
bare, progressive, and participial phrase also licensed an
unfilled conjunct in `What should Laura bike to and Dawn?`. The
selected grammar applies shared form selection to the inversion
construction. It preserves all unanimous observations after fitting
repairs.

### Object capacity during projection

English predicates already carried object capacity in the frame
check. The chart now also uses that property to select the
postverbal projection. Objectless verbs can take adjuncts, and
the object slot stays closed even when the following noun phrase
is a proper name. The existing required-object class and the
objectless class are read from the same argument inventory used
for case capacities in Japanese.

The high-coverage model removes 16 English repairs and adds 2.
It now has 1,820 exact repairs and scores 73,883.694 B under
matched packing, or 80,229.694 B in the separate archive. A
speech-specific nominal class removed 14 additional repairs but
increased matched length by 106.000 B over the first projection
trial. Removing the remaining frame check reopened required
arguments and passives, so the model keeps that check.

A separate object-control trial passed the lower controller to
the infinitive and allowed extraction from the lower verb.
It recovered the report extraction with `ask` but also licensed
one unsupported gap. Its combined Japanese trial recovered ten
`てほしい` case errors at a higher matched length. Neither trial
replaced this checkpoint.

### Matched lexical repertoire

Of the 23,888 lexical word forms in the high-coverage candidate,
1,741 occur in the English observations. `packing --repertoire`
selects the same inventory policy for exp16 and exp17 and checks
that each executable still answers every observed text identically.
It folds supported inflections and derivations into retained roots,
including the lexical exceptions that block a regular form.

| Repertoire | Exp16 matched MDL (B) | Exp17 matched MDL (B) |
| --- | ---: | ---: |
| Complete inventories | 75,471.621 | 73,883.694 |
| Observed types, related stems and known paradigms | 48,241.621 | 48,753.694 |
| Observed types plus verb entries | 58,514.621 | 59,249.694 |
| Observed types plus verb and noun entries | 63,888.621 | 63,473.694 |

The high-coverage grammar needs 1,820 repairs in all four rows.
In 28 constructed lexical probes accepted with the complete
repertoire, the earlier observed-only trial retained 13. Keeping
all verb entries retained 21, including `calibrated`, `reconciles`,
and `embroidered`. The probes diagnose changes in lexical access
outside the observation set. They have no Terra judgments. The
checked-in grammar still uses the complete repertoire.

### Projection tables and observed contrasts

One table specifies the ordinary and gapped hypotheses for each
nonfinite English form. The nominal projections likewise share
a head template. This refactor preserved the multiset of 1,901
expanded alternatives across 260 nonterminals and the complete
observation decisions. Matched MDL fell by 29 B.

`coverage --contrasts` finds observed opposite judgments after a
single token or character edit. At the refactored checkpoint,
the structural grammar solved 399 of 921 Japanese contrasts,
compared with 199 for exp16. It solved 268 of 396 English
contrasts, compared with 195 for exp16. For Japanese, contrasts
with `が` in the accepted text and `を` in the rejected text went
from 1 to 22 solved out of 53. The reverse edit remained unsolved
in all 29 pairs. These counts describe the fitted observation set.

### Raising and tough complements

English raising adjectives supply an ordinary infinitive, while
tough adjectives and nominal predicates such as `a challenge`
require a gap. The same object-capacity check now controls direct
gaps for active and extracted predicates. This accounts for
`a challenge to read` and blocks an object interpretation of
`sigh`. Structural entries for `about` and `soon` replace two
accepted surface patterns.

The resulting model removes 24 English repairs and adds four,
leaving 1,800 total. Matched MDL is 73,796.694 B and the separate
archive measures 80,201.694 B. A broadly productive Japanese
inference of local case roles removed 108 repairs but introduced
404. Many new errors came from treating aspectual `いる` as an
independent existential or attaching the arguments of a motion
purpose clause to the motion verb. Further trials isolate those
projections before assigning case.

### Number selection across coordinated subjects and counters

Correlative coordination lets the nearer conjunct determine
agreement for `either/or`, `neither/nor`, and `not only/but also`.
`Both/and` projects plural agreement. Nouns such as `offspring`,
`fish`, and `sheep` can head either a singular or a plural phrase.
This replaces the `only the` override and explains several
previously repaired clauses with `find out`.

The Japanese classifier `羽` now selects the class of nouns that
it can count, and the topic can serve as another possible head
for a floating counter. A verbal object can also remain
unexpressed, as in `学生は図書館で三冊読んだ`. An overt object
marked by `を` still has to match the counter.

This checkpoint has 1,758 exact repairs and scores 73,736.694 B
under matched packing, or 80,233.694 B in its separate archive.
It removes 46 repairs and introduces four relative to the
previous checkpoint. Seven surface patterns were removed.

A productive Japanese case trial with preserved clause
boundaries moved from 108 repairs removed and 404 introduced
to 53 removed and 53 introduced. A second trial compiled the
same case capacities into a Japanese chart grammar. Adding
independent purpose clauses and attributive path nouns improved
its own score, but still introduced more repairs than it removed.
The checkpoint keeps the narrower Japanese grammar.

### Arguments licensed inside predicate projections

English finite, progressive, perfect, and passive projections
now read object requirements from one lexical frame inventory.
Passives have their own projection. It consumes the promoted
argument and can leave one object in a ditransitive construction.
A stranded preposition is licensed by the verb's oblique entries,
so `laughed at` and `laughed` have different passive projections.
A separate dummy-subject construction licenses `It was reported
that the assistants had left`. These changes replace the global
English sentence scan for frame violations.

Japanese stative predicates project the theme as nominative
under desire and perception. A causative such as `分からせる`
has its own argument structure and permits an accusative theme.
The analysis replaces three broad surface overrides. For
example, `メアリーがジョンに英語を分からせる` no longer
needs a repair caused by the `を分` override.

The model removes 33 repairs and adds two, for 1,727 total.
It scores 79,687.694 B in the separate archive and 73,407.694 B
under matched packing. All unanimous executable predictions
still match the observations.

| Structural errors | English | Japanese |
| --- | ---: | ---: |
| All constraints | 745 | 1,097 |
| Polarity check removed | 1,011 | 1,178 |
| Object capacity relaxed or case check removed | 825 | 1,160 |

`coverage --ablation` reproduces this comparison. For English,
the last row relaxes direct-object requirements and restrictions
inside the chart. For Japanese it removes the case check while
retaining the morphological grammar. These deltas report
separate interventions and are not additive. The exp16 replay at
the preceding checkpoint reproduced all 50 rounds and 5,000
judgments.

### Lexical readings coexist with construction categories

Property words now keep their ordinary lexical readings when
they also select a clause or a gap. That lets `irritating`
serve as a progressive predicate while `interesting to read`
still uses its gap construction. A sentence-initial capital
can mark a common plural, so `Nieces have arrived` gets the
same number analysis as `The nieces have arrived`. Definiteness
and possessive determination can coexist in `all her friends`.

The perception construction accepts both progressive and
passive secondary predicates. `Turn out` selects a particle
followed by an infinitive, and `entreat` uses the ordinary
verbal paradigm. These changes remove the `not ever` and
`by some` surface overrides.

Individual repairs fall from 1,727 to 1,668, all in English.
Matched MDL is 72,880.694 B and separate archive MDL is
79,146.694 B. Two noun-compound trials used attestation
of a nominal head to restrict productive conversion. The
additive and restrictive versions both needed more repairs.

### Japanese auxiliaries that select a continuative stem

The requirement to match the selected form locally applies to
Japanese suffixes as well as English auxiliary projections.
`お帰りになる` and `読みやすい` take a continuative stem.
An intervening converb cannot fill that slot in
`お帰ってになる` or `読んでやすい`. The same local check
blocks the finite form before desiderative or potential endings.

This removes eight Japanese repairs without adding any.
Matched MDL falls by 15 B to 72,865.694 B, and the separate
archive increases by 46 B to 79,192.694 B. The broader
trial, including independently selected past and negative
forms and nominal fragments, eliminates another 12 repairs
at 73,212.694 B under matched packing. That trial also
distinguishes interrogative nominal fragments ending in
`かどうかの問題` from a single `かの問題`.

Reusing the classifier's animate nominal types as existential
subject restrictions fixes two Japanese errors in the narrower
trial, at an extra 194 B under matched packing before the
continuative change. This stays a separate candidate.

### Subordinate operators license polarity within their clause

English conditional, interrogative, and temporal clauses can
license `ever` in their own projection. The grammar parses
initial adjunct clauses and the polar complement of `know`.
`Without` can license the adjacent preverbal adverb in
`waited without ever reading`, while the modifier `without any
letters` cannot license `ever` in a following main predicate.

The model removes nine repairs without adding any, reaching
1,651. The separate archive scores 79,250.694 B and matched
packing scores 72,919.694 B. Allowing a conditional marker to
license beyond the comma created a false acceptance. Extending
licensing through negated reporting also introduced an error
where the negation was inside a relative clause. The new
Japanese relative-boundary variants recovered at most one net
structural case and failed to replace both surface filters.

The English VP ellipsis and gapping trial recovers seven
additional examples without adding repairs, at 73,457.694 B
under matched packing before the subordinate change. It
checks the finite auxiliary or transitive frame in the first
conjunct before admitting a remnant in the second.

At the preceding Japanese morphology checkpoint, 287 of
396 English and 472 of 921 Japanese observed minimal
contrasts were both correct structurally. Exp16 had 195 and
199 respectively. At the current checkpoint, removing
polarity increases structural errors by 276 in English and
81 in Japanese. Relaxing English object limits or dropping
the Japanese case check increases them by 80 and 63.

### Lexical alternations constrain overt and omitted objects

The same English frame inventory now distinguishes verbs
such as `fall`, `exist`, and `collaborate`, which lack an
ordinary direct-object slot, from `examine`, `dislike`, and
`like`, which select an object. The past of `fall` and the
base form of `fell` have distinct projections even though
both are written `fell`. The participles `fallen` and
`felled` keep their respective frames.

The model drops 36 repairs and introduces one, reaching
1,616. The new repair is an observed objectless use of
`examine`. Matched MDL is 72,612.694 B and separate archive
MDL is 78,977.694 B. All unanimous executable judgments
are reproduced.

The initial particle variant projected the same frame for
verbs such as `fall apart`, `drop by`, and `waste away`.
It removed another nine repairs. The variant filters ordinary
adverb readings broadly, so transitive particles such as
`give away` need explicit consideration before adoption.

The lexical projector now derives the complement labels
from one inventory for finite clauses, interrogatives,
extraction, raising, double objects, and perception. Each
word's stems and inflected forms are computed once for this
projection. The structural, surface, and executable
judgments all agree with the previous checkpoint on every
observed text. Matched MDL falls to 72,494.694 B and
separate archive MDL to 78,763.694 B.

### Case selection across Japanese predicate layers

Action predicates keep their accusative theme when a higher
benefactive or desiderative selects their converb. One
conjugation table covers affirmative `読んで` and negative
`読まないで` as well as the other verb families.
`食べないでほしい` keeps the negative inside the requested
action. The nominative theme in `英語が分かる` takes
accusative in the corresponding causative
`英語を分からせる`.

Motion distinguishes the destination from an instrument or
a route. In `車で駅に着いた`, `車で` is transport and
`駅に` is the goal. A corridor can also be a destination,
which keeps the positive observation `廊下に走る`.
Resultative constructions distinguish the marked surface
from the instrument in `壁に名前が鉛筆で書いてある`.

Relative to the unified English projector, the combined
Japanese candidate removes 35 repairs and adds none.
All 15,367 texts require 1,581 repairs, including 974 in
Japanese. Matched MDL is 73,229.173 B and separate archive
MDL is 79,705.173 B. The Japanese controls alone reached
1,599 repairs and 72,735.173 B in matched packing. The
combined model spends the difference on local case and
resultative distinctions. Three mixed-judgment predictions
differ from exp16. The score includes the likelihood cost of
every mixed judgment, and all unanimous executable
predictions agree.

Passive, extraction, and adjunct projections now inherit
their common object restrictions from the English frame
inventory. Their separate lists describe only projection-
specific restrictions. Regular spellings such as
`disappeared` recover the stem through the morphology.
Moving `criticize` into the object-selecting class removes
one additional repair. The result is 1,580 repairs,
73,059.173 B under matched packing, and 79,530.173 B in
the separate archive.

`inspect --tree` now reports the Japanese clause spans
and the active constraint matches using the grammar's
normalization. For example, it identifies the lower theme's
case in `母は子どもに野菜が食べてほしい`.

### The dummy pronoun in evaluative clauses

An evaluative predicate can take a clause after dummy
`it` in `It is obvious that the report was late` and
`They found it to be surprising that the report was late`.
The second projection is available only to selecting
governors. With a full infinitive, `It is easy to review
the report` retains its object, while the corresponding
`The report is easy to review` uses an object gap.

Removing the blanket `it to` override and adding these
projections eliminates 21 exact repairs and creates ten,
leaving 1,569. All ten added repairs concern observed
acceptances of evaluative objects. The structural error
count falls from 1,686 to 1,650. Matched MDL is
73,155.173 B and separate archive MDL is 79,684.173 B.

### Lexical `do` and gaps through controlled infinitives

Lexical `do` selects an action nominal or proform in
`do the work` and `do so`. Auxiliary `did` still selects
a bare predicate. With this distinction, `did the nurse try`
cannot be reanalyzed as lexical `did` with a compound noun
object. The selected infinitive of `try` or `hope` can pass
an object gap, so the grammar distinguishes `Which book did
the nurse try to read?` from the same question with `it`
occupying that slot. The English surface-pattern list is
now empty. Ordinary questions such as `Did she read it?`
use the chart.

The trial also lets `know` carry a gap in a finite
complement. Together these changes remove 11 repairs and
add none. The model has 1,558 repairs and 1,638 structural
errors. It scores 73,412.173 B under matched packing and
80,062.173 B in the separate archive. The immediately
preceding model is shorter under both encodings and needs
more exact repairs.

Before these two changes to English, both members of 295
English minimal contrasts and 501 Japanese minimal
contrasts were correct in the structural grammar. The
exp16 counts are 195 and 199 on the same pairs.

### One Japanese property inventory for lexical forms

The Japanese property inventory moves from its binary
member to editable lexical entries beside the morphology.
The same entries identify an unfinished attributive form and
restrict predicative and adnominal morphology. For example,
`元気だった` uses the copula, and `好きだった本` keeps its
past modifier. `元気かった` and `好きだ本` fail the
corresponding structural checks.

Four Japanese repairs disappear. The model needs 1,554
exact repairs, with matched MDL 73,178.173 B and separate
archive MDL 79,833.173 B. The representation-only trial
preserved every repair and recovered about 270 B under
matched packing. The adopted model also improves coverage.

### Japanese clause nominalization and relative modifiers

The external accusative in `帰ったことを確かめた` attaches
to the nominalized clause, while bare `帰ったを` lacks
a nominal host. The spelling `書きかたを` retains its
nominal reading. The genitive can mark a relative clause's
actor, as in `先生の捨てるゴミ`, while a lexical theme
can need accusative, as in `ゴミを捨てる場所`.

Nominal fragments can contain an adjective or an embedded
interrogative, as in `私が会うのが難しい人` and
`本を買ったかどうかの問題`. These projections replace
five Japanese surface patterns and remove ten exact
repairs without adding any. The adopted model has 1,544
repairs and 1,600 structural errors. Matched MDL is
73,223.173 B and separate archive MDL is 79,945.173 B.

### Agreement and small predications under embedding

The nominal associate of existential `there` determines
agreement in questions as well as declaratives. The
grammar carries that number through perfect auxiliaries
and raising, including `There appears to have been a
mistake`. Evaluative governors share their lexical
inventory across the `it` and `there` complements. Directive
governors can license an existential complement of their
own.

Regular noun plurals such as `letters` remain plural when
their lemmas can also be verbs. The small-clause frame
licenses a predicate with an overt object, as in
`The assistant considers the letters safe`, and preserves
that property in `The letters were considered safe`. A
ditransitive frame continues to license two nominal
arguments.

These revisions eliminate 41 repairs and introduce three,
leaving 1,506. Matched MDL is 73,168.173 B and separate
archive MDL is 80,001.173 B. The three new repairs record
rejections of existential object complements that the
structural lexical frames now admit.

### Referent types in local binding

The existing local binding rule now receives a more
informative type for ordinary artifacts and mass nouns.
`The print repeated itself` has an inanimate antecedent.
The lexical table also adds conventional readings for 74
name spellings found in the corpus. Where the observed local
reflexives supported both readings, the trial retained
ambiguity instead of adding a single reading.

The binary lexicon preserves all other word categories.
Binding still reads
the subject of the reflexive's own clause, as in
`Charles said Nina appreciates herself`. These changes
remove 25 repairs and add none. The model needs 1,481
repairs at 73,080.173 B under matched packing and
79,904.173 B in the separate archive. The source-only
name inventory gives the same corpus predictions at a
higher description cost.

### Experiencer predicates keep their local argument choices

English emotion verbs such as `annoy`, `excite`, and
`irritate` select an object in their verbal projection.
Their participles can still function as properties.
`Tough` selects a gap, and `ready` licenses both the
ordinary infinitive and the gap reading in `The soup is
ready to eat`.

Japanese `読みたい` still admits a nominative theme.
`読みたがる` selects an accusative theme in the
corresponding construction. With `読みやすい`, a
dative experiencer such as `初心者には` can coexist
with the nominative theme. These constraints replace the
surface override for `に読み`.

The adopted version removes 24 repairs and adds none.
It has 1,457 exact repairs and 1,507 structural errors.
Matched MDL is 73,186.173 B and separate archive MDL
is 80,113.173 B. Moving broadly alternating predicates
such as `cure` into the object-required class introduced
several observed false rejections, so the narrower
emotion-verb class is retained.

### Independent sentence queries

The archive at `be210b21` was tested on a shuffled corpus and on
15,367 isolated queries. Each isolated query starts a fresh
process, supplies one sentence in isolation, and compares its
answer with the same sentence in the original batch. All
answers match in both comparisons. The archive digest is
`8bab87722a175e2ee404d2efdd32642248e7a358be0a5f44ece60b8039d66836`.

### Form selection for evidentials and adjuncts

Japanese appearance `そう` can modify a noun after a predicate
stem, as in `降りそうな空`. The reportative use takes a plain
clause, as in `降るそうだ`. Polite forms cannot fill that slot.
The adjunct constraints distinguish negative manner
`食べないで行く` from the finite conjunct use of `なくて` and
constrain the shared subject of `ながら`.

English attributive `like` can modify a noun.
Prepositional `like` selects an object in `looks like these couches`.
With both revisions, 35 repairs disappear and none are added.
The result needs 1,422 repairs and scores 73,334.173 B under
matched packing and 80,354.173 B in the separate archive.

Treating any progressive as an optional temporal anchor before
`前に` also rejected an observed spatial reading, so the adopted
temporal constraint leaves that ambiguity open. Adding a lexical
motion projection for English `go` and `come` removed four repairs
after restoring the activity reading in `went fishing`. Adding
`return` lost three accepted extractions. A separate Japanese
goal and agent trial removed nine repairs. Each expanded the
archive and remains a candidate. Productive English verbal
prefixes and hyphenated heads changed no observed decisions.

### Attachment, bare relatives, and remaining surface rules

English zero object relatives reuse the extracted clause.
Permitting them throughout all noun phrases removed six
repairs but introduced ten. Restricting them to main subjects
and splitting direct gaps from stranded complements removed
two repairs without introducing any, at a matched cost of
178 B. The two earlier false parses treated infinitival
`to` after `want` or `propose` as a stranded preposition.

An English stem table for irregular verbs let complement
and passive projections recover the same lemma. The small
inventory removed one repair at 40 B added under matched
packing. The larger inventory also introduced one new
repair. The exact spelling-to-category automaton was longer
than the current lexical representation by over 6 kB,
before encoding its reader.

Japanese classifier and honorific trials replaced three
surface overrides with counter selection and one with
continuative-stem selection. The first removed one repair
and added 67 B under matched packing. The second preserved
the repair set and added 42 B. A wider Japanese case-domain
trial removed 20 repairs and introduced nine. Its remaining
errors include treating a relative-clause subject as the
matrix subject and counting arguments across a property
clause ending in `くて` or `で`.

The evaluation refactor reuses the executable predictions to
compute training MDL. Extra probes still appear in the layer
comparison and leave the training score unchanged. The audit
replayed all 50 archived rounds and their 5,000 forecasts.

### Degree and measure projections

English comparative morphology licenses `quieter than her`,
`quieter than she`, and `quieter than I am`. An overt
standard clause retains its own agreement. A separate
degree head licenses `more careful` and cannot attach
to an already comparative adjective such as `taller`.

Japanese measurement predicates distinguish a bare
specification such as `高さ20メートルある` from a measured
subject such as `そのビルの高さが20メートルある`. The
measure noun phrase in `10メートルの高さ` can serve
as a copular predicate and needs case to serve as an
existential argument. The comparative standard also
keeps the ordinary property and copular forms distinct.

Both changes remove 24 repairs and introduce none,
leaving 1,398. Matched MDL is 73,659.173 B and separate
archive MDL is 80,770.173 B. The unrestricted suffix
trial scored slightly shorter on the corpus. The
adopted version constrains the productive `-er`
alternation to eligible adjective stems.

### Shared English predicate projections

Active, passive, and extracted readings now consult one
lookup of the verb's lexical frame and stem candidates.
Lexical complement classes group words that share an
inventory of alternatives. An irregular form can supply its
own complementary inventory without duplicating the root's
other grammatical categories.

The refactor preserves all 15,367 decisions at each of the
structural, surface-pattern, and executable layers. It
reduces matched MDL by 159 B to 73,500.173 B. Separate
archive MDL falls by 164 B to 80,606.173 B. There are
1,398 exact repairs.

The structural theory solves 319 of 396 English minimal
contrasts and 558 of 921 Japanese contrasts, compared with
195 and 199 respectively for exp16. With polarity checks
removed, structural errors increase by 274 in English and
81 in Japanese. Relaxing English object capacity adds 127;
removing the Japanese external case check adds 63. These
interventions are measured separately on the saved corpus.

### The compound predicate determines the argument structure

English verb-particle combinations project as a single
predicate. The lexical frame of `waste away` keeps its object
slot closed, and `speak up` does not have a direct passive.
The same machinery retains the object slot in `give away`
and admits the objectless `drop by`. Speech predicates such
as `complain` retain their clausal and oblique readings, with
selected obliques available to the passive.

Japanese lexical compounds require a verbal stem within the
compound. This blocks `そうし倒す`, which would split
`押し倒す`, and allows the aspectual `そうし続ける`.
The benefactive trial also keeps the direction toward the
speaker in the `くれる` frame. A broader restriction on
`やる` rejected one observed gift construction and was removed.

The two grammars together remove 33 repairs with no new
ones. The adopted version has 1,365 exact repairs, a matched
MDL of 74,070.173 B, and a separate archive MDL of
81,390.173 B. An alternate English speech-message
projection changed no observed decisions.

### Repertoire comparison after comparative morphology

The repertoire audit now retains adjective stems that can
produce an observed comparative. For example, retaining
`quieter` can require the stored category of `quiet`. The
same selection policy applies to both archived theories, and
the audit confirms equality of all executable decisions within
each theory before and after restricting the repertoire.

With the shared verb-and-noun scope, matched MDL is
63,864.621 B for exp16 and 63,561.173 B for this exp17
checkpoint. The respective separate archives measure
71,674.621 B and 70,884.173 B. The checked-in lexicon keeps
the complete inventory.

### Causatives preserve the lower predicate's form and arguments

English `make` selects a controller and a bare infinitive in
`made the intern read`; its passive licenses `was made to read`.
The artifact reading preserves a purpose clause in `made a meal
to share`. Directives such as `persuade` require an overt
controller in the active construction.

Japanese causatives keep the lower predicate's morphology
and case choices. The two verbs in `受付に出頭させる` retain
the destination and controller independently. An added
nominative on the controller, an extra dative on an
object-selecting predicate, and a continuative form
before the wrong causative allomorph are rejected.

The refined trial removes 20 existing repairs and introduces
none. An earlier pass rejected nine observed alternatives,
including dative actors for `転ばせる` and an embedded
destination for `出頭させる`. The adopted version retains
those readings. It has 1,345 exact repairs, a matched MDL
of 74,585.173 B, and a separate archive MDL of 82,100.173 B.

### Agreement with quantified restrictors and event nominals

In the quantifier reading of `a lot of`, the restrictor
supplies the number. `A lot of letters have` and `a lot of
water has` use the same projection. A genitive event
nominal such as `the teacher's cleaning` contributes a
separate event reading and can serve as a subject or
as the controller selected by `have`.

This removes 12 repairs and adds none. The model has
1,333 exact repairs. Matched MDL is 74,558.173 B and
separate archive MDL is 82,064.173 B.

A small set of constructed contrasts checked generalization
at the preceding causative checkpoint. Both sides were absent
from the saved corpus. Exp17 distinguished 21 of 23 English
pairs and 18 of 24 Japanese pairs. Exp16 distinguished seven
and zero respectively. The contrasts were designed to
exercise these constructions. They are diagnostic probes,
with no additional respondent judgments.

### Named Japanese constraints and honorific selection

The Japanese clause constraints now have a single named
table. The classifier applies the table in order and the
inspection command reports matches from that same table.

Honorific `お…になる` continues to take a continuative stem.
The active projection now rejects the intervening passive in
`お頼まれになった`. This replaces that surface override and
allows the obsolete `羽借` override to be retired. The
English purpose marker also has an explicit lexical entry
in `in order to`.

The current archive has 1,333 exact repairs. Matched MDL is
74,367.173 B and separate archive MDL is 81,932.173 B.
The named table and honorific change preserve the set of
exact repairs.

### Clause bounds and overt participants in Japanese

The broad chart trial derived finite predicates, clause
nominals, and selected Japanese cases from a typed frame.
The narrower chart variant removed 18 repairs and added
one, at 85,943.173 B in the separate archive. Enlarging the
lexicon from repeated observed forms initially treated
potential `話せる` like an ordinary action and wrongly
rejected its nominative theme. Retyping these forms
restored those readings. The broader archive remained
above the exp16 description length.

The adopted rule checks overt nominatives within recognized
finite event clauses. It retains the affected body-part
reading in `子どもが口が開いた` and allows independent actors
across quotation. The spatial projection also distinguishes
`電車に乗る` from `電車を降りる`, and retains the objectless
frame of weather and animate-existence predicates.

Together these revisions remove 22 repairs and introduce
none. There are 1,311 exact repairs and 1,352 structural
errors. Matched MDL is 74,976.173 B, with 82,678.173 B
in the separate archive.

### Oblique clausal complements and nominal heads

A preposition such as `about` can select a gerundial
clause with its own actor. This preserves `thought about
herself reading the letter` while leaving the ordinary
direct object ahead of an oblique complement. The
earlier ordering trial lacked this clause projection
and introduced 32 repairs.

The nominal projection leaves the final noun responsible
for agreement in `these new newspaper articles`.
Number and antecedent recovery also retain the noun
reading of an ambiguous word such as `associate`.
The lexicon supplies the irregular participle `proven`
and recognizes the consonant onset in `a unicycle`.

Together the changes remove 24 repairs and introduce
none. The model has 1,287 exact repairs and 1,328
structural errors. Matched MDL is 74,673.173 B and
separate archive MDL is 82,435.173 B.

### Productive lexical roles and Japanese orthography

English adjective suffixes replace 838 explicit adjective-only
entries. Strongly adjectival endings such as `-ous` and `-less`
project a modifier. Endings such as `-ful`, `-ive`, and `-ian`
leave room for an ordinary noun reading. Adverb formation uses
the same adjective class, and explicit lexical categories still
take precedence. Treating all these endings as unambiguously
adjectival reduced the archive further but rejected six observed
sentences with `librarian` or `electrician`, and lost noun
readings of examples such as `fable`, `starfish`, and `archive`.

Japanese clause, argument, and polarity checks now share a
normalized analysis string. Width, spaces, and punctuation are
handled before checking the clause. Exact repairs still use the
original text. Changing a saved sentence's terminal punctuation
to its ASCII equivalent changed 7,701 of 8,836 structural
decisions before normalization and two after, without supplying
new judgments.

The archive has 1,287 exact repairs, with matched MDL of
72,779.173 B and a separate archive of 80,656.173 B.
The one additional repair compared with the narrowly adjectival
trial concerns a noun reading of `hopeful`. The preceding
gerundial checkpoint also reproduced all 15,367 executable
decisions when shuffled and when invoked once per fresh process.

### Clausal subject, complement, and modifier positions

English gerunds and infinitives can head a third-person singular
subject. A gerund-selecting preposition still requires a gerund.
Embedded interrogatives reuse the ordinary infinitival predicate
and its open object slot, with `whether` licensed before a
polar infinitive. A control adjective such as `ready` passes
the open object slot through the copula to `read` in
`Which letter was the intern ready to read?`. The same
projection applies under a higher verb and across more than
one auxiliary. Completing the slot with `it` blocks that parse.
An attributive adjective can take an adverb, and degree `so`
can select a result clause.

The Japanese counterpart distinguishes overt finite complements,
nominalized clauses, relative clauses, and causal adjuncts.
`休むと言った` preserves the content marker. `来たかを確かめた`
retains case after the interrogative marker. `買った本` directly
modifies a noun. The earlier indiscriminate rule wrongly rejected
the marked interrogative and some adjective nominalizations.

Together these changes remove 32 exact repairs, with no new
repair. The archive has 1,255 exact repairs and 1,296 structural
errors. Matched MDL is 72,919.173 B and separate archive MDL is
81,010.173 B.

### Japanese participants and derived properties

Classifier heads retain their referent type across a following
restrictor such as `しか`. A floating count can skip local
adjuncts and attach to the actor or the object. `三冊` cannot
count people running to a station, and `三枚` can count sheets
of paper. The participant rules also distinguish time and
location from selected arguments. A recipient of `渡す` takes
`に` instead of introducing a second actor.

Property derivation separates an ordinary adjective from
`渡りやすい`, which retains the path argument of `渡る`.
An earlier uniform adjectival analysis interpreted that
argument as an object of the adjective and wrongly rejected
15 corpus examples. The revised inflection check still
rejects doubled endings such as `開けやすいかった`.

The combined checkpoint removes 31 repairs and adds none.
There are 1,224 exact repairs and 1,261 structural errors.
Matched MDL is 73,902.173 B and separate archive MDL is
82,343.173 B.

### Productive English number and negative prefixation

Singular nouns such as `diagnosis` and `business` no longer
need an entry to override the bare plural-`s` heuristic.
The open adjective and noun readings share 56 entries whose
categories follow from the suffix. Negative prefixes and their
onsets derive forms such as `unkind`, `impartial`, and
`irrelevant`. The shared lexical-scope audit retains the
adjective behind an observed comparison or prefixed adverb
such as `uneasily`.

This removes 461 explicit entries or adverb tags, reduces the
separate archive by 1,050 B, and removes three exact repairs.
The checkpoint has 1,221 repairs and a structural error count
of 1,258. Matched MDL is 72,765.173 B and separate archive
MDL is 81,293.173 B.

The reproducible independence audit is now part of
`verify --independent-queries`. On the clausal-position
checkpoint it returned the same answers for all 15,367 texts
after shuffling and in fresh single-query processes. The
historical replay verified 50 rounds and 5,000 forecasts.

### Clause scope for polarity-sensitive expressions

English `ever` now has a licensed lexical category in the
clause grammar. Negation, restrictive subjects, and selected
nonveridical adjuncts license that category in their own
projection. A selected complement can inherit the environment,
as in `The doctors didn't think the editor had ever visited`.
The license does not come from a negation inside an adjoining
relative clause. Japanese likewise cuts the domain at a finite
adversative link, excludes lexical forms such as `危ない` from
morphological negation, and recognizes a negated event nominal
with an intervening temporal adjunct.

The earlier English projection treated stored `ever` as an
ordinary adverb and introduced 248 repairs. After assigning
it a closed category, the restricted-subject and interrogative
projections restored seven observed positives. The adopted
grammar leaves the original 1,221 repairs unchanged. Matched
MDL is 73,655.173 B and separate archive MDL is 82,651.173 B.

On constructed scope contrasts, the two versions distinguished
10 and 12 of 13 English pairs, and six and 12 of 12 Japanese
pairs, respectively. These are structural diagnostics with
no additional respondent judgments. On the saved observations,
turning off polarity raises structural errors by 274 in English
and 80 in Japanese. Relaxing object and case capacities adds
140 and 80 respectively.

### Japanese past and voice combinations

Past forms share the endings licensed by each consonant class.
An ambiguous written stem retains the union of its verb readings.
For example, both `橋を渡った` and `荷物を渡した` are licensed.
The first pass picked one conjugation for `渡` and `帰` and
wrongly rejected four corpus readings.

The voice projection checks the form selected by the next
auxiliary. `飲ませられた` is licensed, while the same
causative stem with `された` is rejected. Repeated causatives
such as `歩かせさせた` remain available. The refined
past and voice checks together remove 18 exact repairs and
add none. There are 1,203 repairs and 1,240 structural
errors. Matched MDL is 74,032.173 B and separate archive
MDL is 83,178.173 B.

### Possessor number and auxiliary clitics

Number on a possessor no longer constrains the noun that it
possesses. `This student's teachers are ready` and
`These teachers' principal is ready` use the same determiner
projection. A separate lexical reading treats `'s` as `is` or
`has` when the following phrase can be predicative. A genitive
can still span the possessor and clitic, as in `the doctor's
assistants`.

The English argument frame for `care` licenses its selected
prepositional passive, as in `The patients were cared for`.
It does not supply an additional direct-object gap in
`Who can the doctor care for the patient?`

The checkpoint removes 19 repairs and adds two, leaving
1,186 exact repairs. The added repairs are for a tough
construction with `run around` and a possessive gerund
with `looking`. Matched MDL is 74,377.173 B and separate
archive MDL is 83,638.173 B.

The first round's dry run froze 100 forecasts and reproduced
those forecasts when invoked again. It collected no judgments.

### Local referent readings and collective reflexives

The noun projection distinguishes a collective referent from
its singular grammatical agreement. `The committee has
introduced themselves` keeps singular `has` and the collective
reflexive. Ordinary artifacts still use the inanimate reflexive
reading. Eighteen additional name spellings receive a local
referent feature where their conventional reading is consistent
with the observed reflexive contrasts. Names with conflicting
positive evidence remain ambiguous.

Allowing singular `themselves` freely for personal referents
removed 12 repairs but added 33 on these observations. The
collective-only projection removes three and adds none. With
the lexical referent changes, the model removes 30 exact
repairs, leaving 1,156. Matched MDL is 74,143.173 B and
separate archive MDL is 83,485.173 B.

### Structural replacement of the remaining surface overrides

The last ten substring overrides were retired. A relative
clause with a transitive verb and a separately negated matrix
event now keeps its own polarity domain. For example,
`何も食べた学生は眠らなかった` cannot borrow matrix negation
to license `何も` inside the relative clause. An overt
demonstrative object can fill the projected relative gap and
make the second dependency unavailable. Separate rules handle
the object retained under an auxiliary, distributive quantities
under demonstratives, and case before the copula in a cleft.

Simply deleting the overrides added 37 repairs and saved
603 B under separate packing. With the structural replacements,
the archive instead removes nine prior repairs and adds one.
The added repair preserves the observed acceptance of an animal
classifier applied to a person. Structural errors and repair
keys now both number 1,148. Matched MDL is 74,271.173 B and
separate archive MDL is 83,664.173 B.

### Local actors in controlled and scrambled clauses

Object control gives the lower predicate its own antecedent.
The girl binds `herself` in `The boy made the girl wash herself`
and `The teacher wants the girl to wash herself`. The selected
form stays bare after `make` and infinitival after `want`.
An open argument can pass through the selected infinitive.
Japanese `食べてほしい` distinguishes its dative controller
from the goal of a separate motion predicate.

The English polarity projection now follows clause and
predicate relations until it meets a nominal or adjunct
boundary. The same projection applies through the new
control construction. In Japanese, the local frame recognizes
modified and genitive nominals before assigning case roles.
It can reject a duplicate actor or direct object across a
marked adjunct while retaining a separate route argument.

These revisions remove 12 repairs and introduce none.
There are 1,136 structural errors and exact repair keys.
Matched MDL is 74,723.173 B and separate archive MDL is
84,281.173 B.

### Clausal arguments and auxiliary tags

English evaluative predicates can select a finite clause, an
infinitive, or an infinitive with a `for` subject. Raising
predicates such as `find` license the placeholder `it` in
front of the evaluative phrase. Japanese evaluative predicates
distinguish a nominalized clause such as `この本を読むのは難しい`
from a bare finite clause marked as an argument.

A question tag references the auxiliary and subject features
of its matrix clause. The rule accepts `The doctors were ready,
weren’t they?` and rejects mismatched agreement or auxiliary
tense. `Aren’t I?` has the first-person reading of `am`.
Lexical-verb tags with do-support added about 100 B to the
trial without removing any further corpus repairs.

These revisions remove nine repairs and introduce none.
There are 1,127 structural errors and exact repairs. Matched
MDL is 75,125.173 B and separate archive MDL is 84,860.173 B.

### Irregular nominal number

One inflection table gives `fungus` and `fungi` opposite
number features. Agreement, demonstratives, and genitive
possessors use those features. Four corpus repairs become
unnecessary and none are added. Matched MDL is 75,271.173 B,
separate archive MDL is 84,997.173 B, and 1,123 observations
still need exact corrections (334 English and 789 Japanese).

Adding a productive serving interpretation and liquid
classifiers in the same trial recovered one further repair
at 223 B of additional separate archive cost relative to
the irregular-number-only trial. The irregular-number-only
analysis was adopted. Raw LZMA settings and lexical sorting
by language were also tried on the final repair keys. The
best ordering saved 16 B, so the existing repair format
and canonical encoder were kept.

### Case at the edge of a selected clause

The broad particle-stacking trial removed 13 repairs and
introduced six. The latter include a coordinated argument
in `パンと魚とを買った` and a source phrase acting as a focus
in `正男が小包みを送るのはその郵便局からが良い`. A trial
that rejected any directional marker on a benefactive
controller traded one repair for another. The broad trials
were dropped.

The scoped alternative leaves coordinated and focused
phrases available. A finite complement before communication
selects a complement marker. An interrogative argument to
`聞く` and a conditional dependent before `説明が変わる` are
distinct. The route of `通る` keeps its case inside a converb,
and an arrival predicate selects a goal. A source with `から`
can precede a new argument, with the topic and focus readings
still available.

The fitted model removes nine repairs and adds none. The
repair count reaches 1,114, including 334 English and 780
Japanese. Separate archive MDL is 85,034.173 B and matched
MDL stays at 75,271.173 B.

### Review of the selected model

| Evaluation on the saved corpus | Exp16 | Exp17 |
| --- | ---: | ---: |
| MDL with the full lexicon and separate ZIP members (B) | 85,833.621 | 85,034.173 |
| MDL with matched full-lexicon packing (B) | 75,471.621 | 75,271.173 |
| Exact text repairs | 3,117 | 1,114 |
| Structural errors before surface rules or corrections | 3,638 | 1,114 |
| English one-token contrasts jointly correct | 195 / 396 | 348 / 396 |
| Japanese one-character contrasts jointly correct | 199 / 921 | 658 / 921 |

In separate ZIP members, executable source grows from 8,614 to
42,229 B, including vocabulary declared in source. The separate
lexicon member falls from 35,642 to 25,659 B, and
exact corrections fall from 39,694 to 15,398 B. Exp17 has no
surface-rule member. After matching the lexicon and repair
encodings and bundling source, the full-lexicon gain is about
200 B. The earlier local-controller checkpoint remains smaller
at 84,281.173 B with 1,136 repairs. The selected model gives
greater coverage within the full-lexicon budget.

The model ablations remove one mechanism at a time. Disabling
polarity licensing adds 276 structural errors in English and
101 in Japanese. Relaxing selected-object limits in English
adds 141 errors. Turning off the Japanese case-frame check
adds 87. All counts use the same unanimous saved observations.

Thirty hand-written pair probes were run after fixing the
model and excluded any exact corpus overlap. They illustrate
the clause, morphology, and case mechanisms and received no
new judgments. Remaining limitations include an English
relative whose embedded auxiliary lacks the adverb projection,
and a Japanese scrambled classifier whose noun candidates are
skipped when the actor precedes a counted-object predicate.
Matching classifiers against known overt themes repairs the
probe without changing any fitted repair keys. Widening the
adnominal predicate classes also repairs an unobserved polarity
probe without changing the corpus score's repair count. The
selected model retains the existing classifier and negative
clause boundaries.

Extending restrictive subjects to English gap clauses opened
a spurious parse of `A sweater that only Judy liked ever warps`.
The new relative took `ever` as its own final adverb. That
trial removed one corpus repair and added 21. A global
restriction on the position of `ever` also rejected ordinary
examples such as `A lot of legislatures did not ever worry
Julia.`
That trial removed three repairs and introduced 87. The
parse evidence locates the decision at the adverb attachment
inside the gap clause. Keeping its final adverb position
outside the licensing projection distinguishes the sweater
example from `The meter that nobody has ever tested stopped
working.` and preserves `I have not seen it ever.` The scoped
trial changes no corpus repair keys. It adds 46 B in separate
packing and saves 7 B in matched packing. The selected model
retains the earlier rule set for the release audit.

| Shared English lexical scope, matched packing | Exp16 (B) | Exp17 (B) |
| --- | ---: | ---: |
| Observed spellings and their lexical dependencies | 48,279.621 | 53,558.173 |
| Also retain verbs | 58,561.621 | 64,062.173 |
| Also retain verbs and nouns | 63,872.621 | 67,219.173 |

Each restriction preserves every fitted binary judgment within
its own model. The total-size result favors exp17 with the full
lexicons and exp16 with each restricted scope.

The selected archive was used for the normal `cycle --prepare-only`
entry point. Two invocations froze the same first batch of 100
forecasts, and no observations were collected.

### Archive verification

The archive with SHA-256
`8eaa8d5c57f3bfa482e00414716b7e8e328d17541cd39aedd44ea3719b5f25da`
reproduces all 15,326 unanimous texts. Four of the 41 mixed texts
receive a different binary answer from exp16. The corresponding
mixed-observation cost is included in the MDL. English corrections
comprise 163 false accepts and 171 false rejects. Japanese corrections
comprise 728 false accepts and 52 false rejects.

All 15,367 predictions agree between the normal batch, the shuffled
batch, and individual calls in fresh processes. Replay verifies 50
archived rounds and their 5,000 judgments. `compare --normalized`
refits exactly the same archive, and `pack` produces the same digest.
The shared chart recognizer exposes derivations for inspection.
Running both archives with the chart runtime from before that change
reproduces all 15,367 predictions of each archive.
The full test suite passes all 320 tests. Ruff and ty checks pass.
