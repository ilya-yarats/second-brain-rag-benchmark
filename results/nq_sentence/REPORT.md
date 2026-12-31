# How much context does a citation need?

**Natural Questions · Series 2 · Experiment 5 · 31 December 2026**

[Русский обзор и примеры](report.ru.html) · [Detailed tables](TABLES.md)
· [Reproduce](README.md) · [Roadmap](../../docs/ROADMAP.md)

**I would keep the whole paragraph for verification.** It preserved the
most exact, supported answers in both pipelines and tied or improved on
the count of unsupported deliveries. Adding neighbors improved some
individual citations. The overall advantage over a single sentence was
inconclusive. No filter preserved 90% of the original exact supported
count, so this is a research choice for the next comparison.

## Same answers, different amounts of evidence

Each row starts from the same 200 questions for its pipeline. The support
columns use the entire cited paragraph as a common reference. The last
column also requires support in the text actually shown to the checker.
The unfiltered row treats the cited paragraph as the displayed evidence.

| Reader and scope | Delivered | Unsupported | Unclear | Exact + supported / 160 | Exact + supported in both views |
|---|---:|---:|---:|---:|---:|
| 3B · Unfiltered | 136 | 47 | 31 | 27 | 27 |
| 3B · One sentence | 72 | 6 | 19 | 21 | 20 |
| 3B · With neighbors | 72 | 5 | 19 | 20 | 20 |
| 3B · Paragraph | 74 | 5 | 19 | 22 | 22 |
| 7B · Unfiltered | 117 | 9 | 31 | 40 | 40 |
| 7B · One sentence | 88 | 5 | 23 | 32 | 28 |
| 7B · With neighbors | 87 | 5 | 21 | 33 | 33 |
| 7B · Paragraph | 93 | 4 | 24 | 34 | 34 |

The full check retained 22/27 (81%) for 3B and 34/40 (85%) for 7B.
The minimum counts for the 90% screen were 25 and 36, respectively.
The rates of clear failures among full-check deliveries were 5/74 and
4/93. The 19 and 24 unclear deliveries are important. If unresolved
answers count as failures too, 7B with neighbors has 26 such cases
versus 28 for the paragraph.

### Did adding neighbors help?

The primary contrast is neighbors minus one sentence. Counts are paired
by question. Brackets show the prespecified 98.75% intervals.

| Pipeline | Exact + supported change | Gained / lost | Unsupported change | Introduced / prevented |
|---|---:|---:|---:|---:|
| 3B answered, 7B checked | −1 [−7, 4] | 2 / 3 | −1 [−6, 3] | 1 / 2 |
| 7B answered, 3B checked | +1 [−6, 9] | 5 / 4 | 0 [0, 0] | 0 / 0 |

Neither pipeline cleared the required positive lower bound for benefit.
The 7B zero-width interval occurs because both filters released the very
same five unsupported answers. It cannot establish equal population risk.
In total the neighbors changed 14 release decisions on 3B and 19 on 7B.

**The text a user can inspect improved in some cases.** On 7B, 28 of
the exact answers were supported by both the paragraph and the displayed
single sentence. With neighbors this rose to 33. The 3B count stayed at
20. This secondary result is worth testing on fresh questions. Full and
short evidence can also disagree. Seven 7B windows looked sufficient
while the paragraph received an unclear grade before filtering. Short
text can hide qualifications, and judgments can vary between readings.

**Some context windows were identical.** One-sentence sources made the
first two views identical on 14 proposals for 3B and seven for 7B.
Adding neighbors already covered the entire paragraph on 53/136 and
45/116 valid selections. On the 83 and 71 proposals where the paragraph
added text beyond the window, going to the whole paragraph changed
exact supported counts from 13 to 15 and 18 to 19 respectively.

**The paragraph check returns more answers.** In a descriptive comparison
at equal volume within each annotation group, all 7B arms retain 87
answers in expectation. The paragraph then has 31.4 expected exact
supported answers and 3.7 unsupported, compared with 33 and five for
neighbors. The small difference in raw useful counts depends on volume.
The paragraph also avoids a separate selection call.

## Two cases to inspect

* **Brent Barry**, `26566aeb85573aee`. Both base answers gave 1996.
  3B picked sentence 3, about NBA championships. Sentence 4 gives the
  dunk contest year. The verifier blocked the isolated sentence, then
  passed the window. 7B picked sentence 4 directly. It uses a pronoun.
  Both blind readings accepted it with the title, but its verifier
  marked it unclear until the surrounding sentence was added.
* **Steam**, `5bc2f1a862c3709d`. 3B chose sentence 1, about steam forming
  when water boils. Sentence 2 discusses visibility. Only sentence 3
  states the nominal temperature at standard pressure. Both blind
  readings supported the proposed 100 °C from the paragraph, yet
  the verifier rejected it even with all four sentences. The short
  reference includes Fahrenheit too. This case illustrates evidence
  and verifier behavior, independently of exact matching.

The [Russian view](report.ru.html) highlights the original selected
sentences and surrounding text. These examples were chosen after scoring.

## Controls and failure handling

3B returned 136/136 valid main IDs and 7B returned 116/117. The latter
emitted zero for `54319db7b09cd27f` and for one removed-source control.
The two short filters withheld those cases. The independent full check
also rejected them. ID validity does not guarantee support.

The 20 empty cases per model already had no valid source ID and stayed
withheld. This follows from the original parser. No new selection ran on
them. In the 20 matched intact and removed panels, exact supported
counts for the neighbors check fell from three to zero on 3B and seven
to one on 7B. The surviving answer to `05edbfffe7b0c67e` is “North America”.
The annotated Greenland paragraph was candidate 53. After removal,
candidate 87 still supported the answer. This is an alternative source
and receives no credit for matching the annotated location.

## What was held fixed

The [plan](../../docs/plans/nq-sentence.md) was committed at `6f84a42`
before selection. This is a follow-up on a known development set. It reuses
the same 200 public Natural Questions as [study 4](../nq_quote/REPORT.md),
including 120 higher-agreement references, 40 lower-agreement references
and 40 questions with no answer annotated on the original page. The
annotated location was in the top five for 112/160 reference questions.
The positions, proposed answers, cited articles and paragraph IDs never
changed. No search or answer generation was repeated.

* **Unfiltered** uses the archived JSON proposals that passed syntax and
  source checks. The other questions remain in every denominator. For
  3B this includes 61 refusals and three malformed responses. For 7B it
  includes nine refusals and 74 malformed responses.
* **One sentence** uses the original generator as a selector, providing
  only the question, proposed answer, article title and numbered text of
  the selected paragraph. It must choose the most relevant sentence even
  for a bad answer. Only a valid one-based integer is accepted.
* **With neighbors** expands that same selection one sentence each way,
  stopping at the edges. Both short arms use exact slices of the archived
  NQ text. There is no copying, normalization or number repair.
* **Paragraph** uses the entire cited paragraph, independent of selection.
  Each filter sees the same question, proposed answer, title and support
  rubric. Only a verdict of S releases the unchanged answer. The other
  Qwen size verifies each proposal. 7B checks the 3B pipeline and 3B
  checks the 7B pipeline. The readers share a family and use different
  generation instructions. Comparisons are within pipelines.

Across controls and main cases, the deterministic English splitter found
679 units in 192 unique cited paragraphs. It handles common abbreviations
and closing punctuation heuristically. Sentence ends near initials and
abbreviations remain fallible. The original text and half-open ranges are
available in the [trace](selections.json). A valid number proves only that
the range exists.

The local run used 4-bit Qwen2.5 Instruct weights on Apple M1, greedy
decoding, seed zero, five output tokens and batches of six. There were
274 distinct selector calls and 380 new verifier calls. The previous
verifier results were reused only on matching prompts for the same model.
Identical requests in different arms share a single decision. The frozen
paragraph comparison exactly reproduces the previous filter. The prior
quote-writing arm generated different answers and is outside this paired
comparison.

## How outcomes were graded

The **common outcome** uses two blind readings of the full cited paragraph.
N means both found absent or conflicting evidence. S means both found
clear support for the requested relation. U includes partial or ambiguous
evidence and all disagreements. Evidence support is distinct from factual
truth and from matching the reference location. An **exact supported**
answer also matches the normalized short reference. It can miss equivalent
phrasing. That metric has 160 opportunities. Unsupported deliveries are
counted on all 200.

A second measure asks whether the **text shown** independently supports
the answer. Only the question, proposed answer, title and evidence appeared
on each card. Two readings agreed on 301/321 new cards. Another 263
distinct cards exactly matched the earlier archive and retained their
original readings. The ledgers provide reasons and permit replay. Ratings
are fallible and no external adjudication was performed. A change in a
grade may reflect ambiguity or differences between readings.

For each comparison, one bootstrap draw resamples whole questions within
the three strata. The primary contrast uses 10,000 draws, seed zero, and
98.75% intervals for two endpoints on two pipelines. Other intervals are
descriptive 95% bounds. These summarize variation in questions conditional
on the observed decisions. They do not estimate run-to-run or rater
uncertainty. [Tables](TABLES.md) include changed-text subsets, individual
flips, equal-volume expectations, exact location checks and controls.

## Decision for the next study

Carry the full-paragraph verifier as the reference for experiment 6.
Keep sentence highlighting as a display hypothesis. Measure retrieval
recall separately from downstream answer quality, then compare BM25,
dense retrieval, hybrid retrieval and reranking. The current study cannot
resolve retrieval misses or demonstrate transfer to other documents.

[Source data and CC BY-SA 3.0 attribution](README.md#attribution) ·
[Run manifest](manifest.json) · [Decisions](decisions.json) · [Metrics](metrics.json)
