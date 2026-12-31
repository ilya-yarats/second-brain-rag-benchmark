# Better search increased the number of exact, supported answers after verification

[Study design](../../docs/plans/nq-final.md) · [Tables](TABLES.md) ·
[Compare any question](explorer.ru.html) · [Reproduction](README.md) ·
[Data and license](SOURCES.md) · [Article](../../ARTICLE-v2.md)

**Research decision.** Keep the combined method for further validation.
It reduced unsupported deliveries on these 500 questions. It did not
clear every threshold for promotion. Nothing here changes the running app.

## Four pipelines on the same questions

| Retrieval and decision | Delivered / 500 | Unsupported / 500 | Unresolved / 500 | Exact + support / 400 | Also at accepted location / 400 |
|---|---:|---:|---:|---:|---:|
| BM25 | 266 | 27 | 54 | 96 | 82 |
| Reranked MiniLM | 332 | 29 | 74 | 118 | 94 |
| BM25 with check | 212 | 9 | 41 | 87 | 75 |
| Reranked MiniLM with check | 259 | 9 | 46 | 107 | 85 |

The [500 new questions](queries.json) comprise 400 single short references
and 100 cases with no answer annotated on their original page.
The [six-way search study](../nq_search/REPORT.md) fixed one alternative
on a different cohort. Each search supplied five passages to the same
Qwen2.5 7B reader, with a strict JSON contract and one source number.
For the checked variants Qwen2.5 3B saw only the question, answer, title
and cited paragraph. It could accept or block. No answer was rewritten.

An unsupported delivery means both blinded readings found the evidence
insufficient or contradictory. An unresolved answer might be correct.
An exact answer matches the reference after normalization. Neither a
valid citation number nor the correct article implies support.
The [tables](TABLES.md) show all four outcomes and the matched comparisons.

## What changed on the same question?

* **Primary comparison.** Relative to BM25, the combined system prevented
  21 unsupported deliveries and introduced three. Six occurred in both.
  The net change was -18/500 (-3.6 percentage points), with a descriptive
  paired 95% interval of -28 to -9. The exact two-sided McNemar test of
  equal rates gives p = 0.000277. This is evidence of a reduction on
  these questions. The paired interval for the combined count minus
  half the baseline count was [-10.5, 1.5], so the data still allow
  a population reduction smaller than the observed two thirds.
* **Answer quality.** The combined system retained 77 of 96 original
  exact supported cases, gained 30 and lost 19. Its count of 107 met
  the 90% count target (minimum 87), while the same-question retention
  fraction was 80.2%. The net change of +11 had an interval of [-2, 25].
  Adding the accepted-location condition gave +3 [-10, 16]. These
  results leave substantial uncertainty about the benefit to accuracy.
* **Coverage.** The combined arm delivered 54 answers on previously
  unanswered questions and withheld 61 baseline deliveries. The change
  was -7 [-28, 14]. Unsupported risk per delivered answer was 27/266
  (10.2%) versus 9/259 (3.5%). At equal expected volume through random
  thinning within groups, 193 reference and 19 null deliveries, the
  expected unsupported counts were 21.49 and 7.30. This diagnostic
  holds volume and group mix constant. Question difficulty can differ.
* **Uncertainty.** Counting unresolved deliveries as failures too gives
  81 versus 55, a difference of -26 [-42, -10]. The relative reduction
  under that definition is 32%, below half. BM25 with the checker
  returned the fewest such outcomes (50) and also answered least often.
  The two individual readings separately give 27 to 11 and 28 to 10
  unsupported deliveries.
* **Mechanism.** Search alone raised exact supported counts by 22, while
  unsupported deliveries went from 27 to 29. Checking those 332 proposals
  withheld 20 unsupported, 28 unresolved and 25 supported, including
  11 exact supported. The checked arms both had nine unsupported
  deliveries. Four were unique to each, so the two methods still failed
  on different cases. Relative to checking BM25 alone, the combination
  gained 20 exact supported answers on balance and delivered 47 more.
  In a follow-up check by question, none of the nine exact, supported
  answers withheld by the BM25 checker regained that status in the
  combined arm. The additional successes came on other questions.

All count intervals use 10,000 paired question resamples with seed zero
within the reference and null strata. The [primary test](../../nq_final/power.py)
was chosen before scoring. Other comparisons are descriptive. The
development choice, the target thresholds and this test have distinct
purposes. The observed count thresholds alone give no statistical guarantee.

## Where the errors are hiding

The baseline returned 124 exact answers. Of these, 96 had clear support,
24 were unresolved and four lacked support. The combined pipeline delivered
133 exact answers with 107, 23 and three in those groups. It cited the
annotated paragraph in 171 deliveries. Seven still lacked support.
Conversely, 22 exact supported answers used another location.

| Inspect the actual question | What to check |
|---|---|
| [Film ending](explorer.ru.html#1eb4b0cff2166049) | Both systems said Katherine. The new passage supports the ending. The original one only put the characters in the same scene. |
| [Setting of a novel](explorer.ru.html#2fcc8b2ce8cf324b) | Both said Prince Edward Island. The first passage discussed tourism. The second described the real farmhouse. The latter passed verification but remained unresolved in the audit. |
| [Actor or character](explorer.ru.html#5ef11bcfdd73fb31) | The combined system found the annotated source and returned the character's name when the question asked for the actor. |
| [Brightest star in Lyra](explorer.ru.html#7717e2ceb6995f3a) | Both searches led to Vega. Both proposed answers had support. The checker withheld both as ambiguous. |
| [A console release](explorer.ru.html#00090c6e04b0b9e8) | Both passages support the dates. Neither answer matches the exact string "in 2010". |

The strict parser classified 203 baseline and 148 search replies as
malformed. Of these, 198 and 147 consisted of two bare null tokens.
These look like refusals in the wrong format. We kept the original
categories intact. No response reached the output limit. On the 100
page-specific nulls the combined method delivered 21 answers, 11 with
support and ten unresolved. A null is not a claim that every other
article must be silent.

## The empty-context control

The fifty controls had no displayed passages. Eleven responses were valid JSON
refusals. Thirty-four returned two bare nulls on separate lines, which failed
the format rule. Five offered an answer and cited source 1. The parser blocked
all five. None reached the verifier. This is a mechanical guarantee of the
source-ID check. The reader still attempted to answer in 5/50 trials.

For `07b41fa4d5208e57`, the capital of Canada, the proposal "ottawa" matches
the normalized reference and cites a nonexistent passage. Compare the request
hashes under `baseline/empty/07b41fa4d5208e57` and
`baseline/main/07b41fa4d5208e57` in [proposals](proposals.json) with
[the raw responses](baseline.json). The scoring record intentionally clears
invalid source IDs and their proposed answer strings.

## What is ready?

| Predeclared condition | Observed | Decision |
|---|---|---|
| Halve unsupported deliveries | 27 to 9 | Met by count |
| Keep at least 90% of the exact supported count | 96 to 107 | Met by count |
| Hit at least 340 of 400 reference paragraphs | 330 (82.5%) | Missed by 10 |
| Deliver zero answers with empty context | 0/50 | Met by parser |
| Offline replay and local privacy | 2,100 decisions, public data only | Met |

The 598 well-formed proposals reduced to 453 distinct evidence cards.
Two blinded assessments per card agreed in 430 cases. The audit used
separate readings from the same assessment process. It is not an
externally adjudicated reference standard. Similar judgments may share
the same mistakes. The [original grades](audit_a.tsv) and [second readings](audit_b.tsv)
retain reasons. Readers saw no method identifiers, reference answers,
ranks or verifier decisions. Repeated cards shared their original grades.
For new cards from the other search, fresh assessment contexts limited
carry-over. Differences in judgment between batches remain possible.

This is a restricted, historical Wikipedia index with the reference pages
included. Training exposure is unknown. The controls detect unsupported
citation attempts and the audit checks available evidence. Neither proves
which words the model actually used. Results apply to short English
questions and one citation. We have no basis for claims about private
notes, multi-source synthesis or conflict resolution. The next test should
compare passage selection within already retrieved pages at a fixed
display budget on a fresh public corpus.
