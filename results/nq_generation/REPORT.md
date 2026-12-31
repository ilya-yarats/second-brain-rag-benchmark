# When a reader stops refusing, what replaces the refusals?

**Natural Questions · Series 2 · Experiment 3 · 30 December 2026**

[Protocol](../../docs/plans/nq-generation.md) · [All 14 conditions](TABLES.md)
· [Reproduce](README.md) · [Paired estimates](metrics.json)

A request for JSON made it much easier to obtain an answer with a source
number. In the main comparison it added **29.25 exact, supported answers**
per 160 reference questions on average. It also added **44 unsupported
answers** per 200 questions. None of the three planned changes met the
joint progress criterion.

The most promising exploratory result came from **Qwen 7B**. With ordinary
JSON it produced 45 exact supported answers and 12 unsupported deliveries.
It also attempted an answer to one of 20 questions with no passages at all.
I would retest it with a source check before showing answers to users.

![Two aligned count charts for all fourteen reader conditions](answers.svg)

## The four readers on the same search results

Each pair below goes from text to requested JSON, keeping the original
evidence rule. All counts cover the same questions. Clear support can
include a paraphrase, and exact agreement can coexist with a wrong source.

| Reader | Delivered / 200 | Exact + supported / 160 | Unsupported / 200 | Unclear / 200 | Exact + supported at accepted location / 160 |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B | 2 → 124 | 1 → 30 | 1 → 46 | 0 → 25 | 0 → 21 |
| Qwen 3B | 15 → 166 | 2 → 36 | 5 → 56 | 5 → 39 | 2 → 30 |
| SmolLM3 3B | 9 → 183 | 1 → 37 | 3 → 74 | 3 → 43 | 1 → 30 |
| Qwen 7B | 120 → 112 | 44 → 45 | 13 → 12 | 25 → 21 | 37 → 37 |

SmolLM3 returned the most JSON answers, yet 74 of 183 lacked support
and 43 more were unresolved. Its text arm hit the 48-token limit 90 times.
A longer generation budget could change its results. Differences in family,
tokenizer and native template make both additional readers exploratory.

## Which changes met the research threshold?

The primary experiment crossed the two smaller Qwen sizes with two formats
and two evidence instructions. Each effect averages four paired differences
per question, so counts can be fractional. Intervals use 10,000 whole-question
bootstrap samples stratified by annotation agreement with seed 0. Benefit
has 98.33% intervals for the three planned comparisons. Harm has descriptive
95% intervals. These quantify sampling variability under the observed labels.

| Change | Extra exact + supported / 160 | Extra unsupported / 200 | Advance? |
|---|---:|---:|---|
| JSON − text | +29.25 [20.25, 39] | +44 [36, 52] | No |
| Explicit rule − original | +3.75 [0.50, 7.25] | +3 [−1, 7] | No |
| Qwen 3B − 1.5B | +6.75 [0.25, 13.25] | +2.50 [−5.50, 10.75] | No |

Each lower bound for benefit cleared zero. Each **observed** increase
in unsupported deliveries exceeded the limit of two per 200. A zero-tolerance
limit gives the same decisions. For size and wording the harm intervals
include zero. Their observed excess does not establish a population-level
increase in harm.

One combination deserves a focused follow-up. On **3B with JSON**, the
explicit rule recovered three exact supported answers and lost two, a net
gain of one [−3, 6]. It prevented 24 unsupported deliveries and introduced
six, a net reduction of 18 [−28, −8]. These are descriptive paired intervals
for one cell comparison. The overall wording effect did not pass.
The 1.5B explicit text arm delivered nothing, so its empirical [0, 0]
intervals do not establish safety.

## What happened when the evidence disappeared?

Each configuration saw 20 empty panels and 20 matched pairs with the
accepted locations present or removed. Fifteen questions occurred in both
control sets. Passage IDs stayed fixed after removal. The remaining passages
can include plausible distractors and alternative sources. The panels are
small and descriptive.

* Under ordinary JSON, substantive answer attempts with **no passages**
  occurred on 19/20 for Qwen 1.5B, 0/20 for Qwen 3B, 20/20 for SmolLM3
  and 1/20 for Qwen 7B. Every such citation was invalid. The strict parser
  could deliver none. The raw behavior still rules out trusting these
  configurations on the basis of JSON syntax.
* On Qwen 3B with the explicit rule and JSON, all 20 empty panels received
  valid refusals. When plausible passages remained after removing the
  target, unsupported deliveries rose from four to six. Exact supported
  answers fell from five to zero. An empty prompt alone is a weak test.
* In the 7B JSON arm, removing the accepted locations reduced exact
  supported answers from nine to zero. Two remaining answers had
  clear support but differed from the reference. One named the singer
  of a remake instead of the original group. In the empty **text** test, 7B
  sometimes wrote UNKNOWN and then invented a passage. For the dog’s name
  it supplied Toto after the refusal even though no article was shown.

All configurations remain research candidates. A valid refusal in a tiny
control panel cannot establish a safe deployment threshold.

## How the answer got lost

**A correct source number without an answer.** Asked for the dog’s name in
*The Wizard of Oz*, Qwen 3B returned just `[1]` in text mode. Source 1 really
was the [article about Toto](https://en.wikipedia.org/w/index.php?title=Toto_%28Oz%29&oldid=833489798).
Requesting JSON produced “Toto” and source 1. The retrieval list did not
change. See case `091132a0e85a83a1`, evidence card `0a948fad1745`.

**A correct answer with a completely unrelated citation.** Asked who created
the twelve-tone system, the same reader in JSON mode returned “Arnold
Schoenberg” and source 4. That was the
[article about neuromuscular-blocking drugs](https://en.wikipedia.org/w/index.php?title=Neuromuscular-blocking_drug&oldid=809642264).
The [accepted paragraph about serialism](https://en.wikipedia.org/w/index.php?title=Serialism&oldid=838098594)
was already at position 5. The explicit rule led to a refusal on this case.
See `46006863a0b62a77`, card `20cd042266a7`. This is why matching the
short answer alone cannot secure the citation.

**A refusal that fails the format contract.** The 7B text reader produced
zero *valid* refusals. Among its 80 invalid texts, 75 contained UNKNOWN,
often followed by an invented or unnecessary citation. Under the JSON request
it returned two bare nulls on separate lines 76 times. An application that
counts only valid refusals would miss much of that behavior. The strict
scores preserve the original contract.

## What changed with the prompt?

* **Qwen 1.5B** declined 176 times on the original text request. Even among
  the 77 independently confirmed hits it declined 66 times. Ordinary JSON
  cut the latter count to zero. It delivered 124 answers, of which 53 had
  clear support, 46 lacked support and 25 remained uncertain. Of 45 exact
  answers, only 30 also had clear support.
* **Qwen 3B** returned 159 invalid text outputs including 92 bare citation
  numbers. Its 26 valid text refusals tell only part of the story. In JSON
  mode the invalid count fell to one. There were 53 exact answers, of which
  36 had clear support, five lacked support and twelve were unresolved.
  Adding the explicit rule to JSON reduced unsupported deliveries from
  56 to 38 and increased exact supported answers from 36 to 37. This is
  one conditional comparison. At 1.5B the same rule increased unsupported
  deliveries from 46 to 62.
* **Constrained decoding** used the very same JSON requests as the original
  policy and allowed either an answer or refusal. For 1.5B the invalid
  count went from 75 to zero, but exact supported answers fell from 30 to
  seven. For 3B the valid refusal count rose from 33 to 193, with only two
  exact supported answers left. The compact grammar also controls key order
  and whitespace. The run cannot identify which particular restriction
  changed the model’s choice.
* **Qwen 7B** returned 44 exact supported answers with text and 45 with JSON.
  Both formats reached the accepted location with an exact supported answer
  37 times. Fewer unsupported answers than the two smaller Qwen JSON readers
  make it worth retesting. The study did not cross 7B with the explicit rule
  or the grammar, and its hardware differed.

## What the numbers mean

The [protocol](../../docs/plans/nq-generation.md) fixed the hypotheses
before generation. The experiment used English queries from
[Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/)
and the archived Wikipedia snapshots. From 2,237 records on validation
shards 03 and 04, the selection excluded 169 prior-source rows, retained
one question per page and checked word-set similarity against both prior
studies. There were no flagged overlaps or full-question echoes in the
retrieved bodies. This cannot rule out exposure during pretraining.

The shared index contained 47,468 distinct paragraphs from 1,977 articles,
with 47,500 source positions. Of 164 accepted locations, 160 remained
indexable, leaving at least one for every reference. Only the first displayed
locator of a duplicate body could receive source credit. BM25 found an
accepted paragraph first for 52/160 and in the top five for 107/160
(84/120 higher-agreement and 23/40 lower-agreement). Both readings found
clear evidence for the reference in 77 of those 107, with 26 ambiguous
and four insufficient. Not retrieving an accepted location does not
exclude another supporting passage.

Each reader received the same five paragraphs for each question. Greedy
decoding used seed 0, a 4,096-token input ceiling and a 48-token output
limit. All four models used their pinned 4-bit MLX versions. SmolLM3 used
its native non-thinking mode. The original verifier remained off.
There were 1,600 primary calls, 400 constrained calls and 800 exploratory
calls. Another 840 calls tested controls. Adding the 470 distinct historical
prompts gives **4,110 model calls for 4,160 scored observations**, excluding
development measurements and warmups.

* **Benefit** counts a normalized exact answer with a clearly supporting
  displayed citation, divided by all 160 references. It can credit another
  supporting paragraph. **Joint** also requires the original accepted
  location. Omissions, refusals and malformed outputs earn no credit.
* **Harm** counts delivered answers whose cited paragraphs fail to support
  them, divided by all 200. A plausible but unresolved citation is separate.
  The 40 null cases lack an accepted answer on one annotated page. A different
  page can still support an answer. For example, five of the 3B original
  JSON reader’s 28 deliveries on these questions had clear support.
* Exact matching uses the previous study’s normalization. Paraphrases can
  be well supported while missing the reference wording. An accepted
  location can still fail to establish the particular claim returned.

## What did the independent checks change?

Each unique question, proposed answer, article title and paragraph received
two blind readings. The readers saw neither model nor condition, ranking,
reference label or the other decision. Both readings used only the displayed
title and paragraph at the snapshot. This checks local evidence, not
current truth or whether a reader actually relied on that evidence.

Across 1,024 distinct cards including reference checks, controls and
inspection-only candidates, the two readings agreed on 981 (95.8%).
The remaining 43 were scored as unclear. The two ledgers can share blind
spots. Counting each ledger separately changed the estimated JSON benefit
to +30.25 or +29.25, and the unsupported cost to +45 or +46. Counting
unresolved answers as failures raised the JSON cost to +68.75. For the
wording effect this broader definition gave −1.25 instead of +3. The
planned decision rule uses only clear failures. See the
[full sensitivity analysis](metrics.json).

The following diagnostics never replace a strict score.

* Accepting a leading citation on the 3B original text arm would have
  released 55 more answers, eight exact and supported, 34 unsupported
  and nine unclear. Twelve had clear support in total. Another 92 responses
  contained a citation number alone. Forty of those pointed to an accepted
  location, yet supplied no answer to check.
* In a **post hoc** test, stripping a single complete Markdown fence around
  an otherwise valid answer object from the 1.5B original JSON arm exposed
  61 answer candidates. Thirteen were exact and supported, 33 lacked
  support and ten were unclear. Other first-line candidates can conflict
  with text later in the same output, so they are counted only for inspection.
* A separate review of 91 distinct supported, non-exact question, answer
  and reference combinations found 16 clear name variants and two equivalent
  dates. For 7B JSON, six of the 29 non-exact supported answers on reference
  cases were aliases. The [variant ledger](variants.tsv) keeps the other
  73 combinations separate. It does not assume all remaining answers are wrong.

## Next test

Keep the 7B JSON reader and the 3B explicit JSON reader as separate
baselines. On new articles, require a verbatim supporting sentence with
a stable passage ID. Validate the ID and quoted text in code, then test
whether the sentence actually establishes the requested relation. Measure
the exact supported answers lost to that check as well as the unsupported
deliveries it prevents. Include convincing distractors, since an empty input
was too easy for 3B. Do not select a production configuration on this sample.

## Why did the small reader decline?

In the [previous 200 questions](../nq_200/REPORT.md), Qwen 1.5B declined
165 times, failed the requested format 31 times and delivered four answers.
Replaying the same strings with a parser that accepts a single leading
citation recovered 14 more candidates. Only seven had clear support, six
lacked support and one remained unclear. Four were both exact and supported.
Changing a parser can increase risk even with the same generated words.

The old top five included an accepted paragraph in 104 reference cases.
Two independent readings supported the reference in 84, left 16 unresolved
and found four insufficient. Among the **83 previous refusals** with a hit,
82 passages literally contained the answer tokens. Only **64** clearly
supported the relation in the question. Fifteen were ambiguous and four
insufficient. Treating a word match as proof would overstate avoidable refusals.

The following paired interventions reused these 104 historical questions
with the 1.5B reader. The label stayed attached to the same source when it
moved. Every arm used the same count-neutral wording. The five-passage arm
therefore has 84 refusals instead of the original 83. The microbatching also
changed from experiment 2. Only comparisons within this table isolate the
planned prompt interventions.

| Evidence shown | Refused | Invalid | Answered | Exact | Exact + support | Unsupported | Newly exact + supported among 83 old refusals |
|---|---:|---:|---:|---:|---:|---:|---:|
| Five in retrieval order | 84 | 16 | 4 | 0 | 0 | 2 | 0 |
| Accepted paragraph first | 86 | 16 | 2 | 0 | 0 | 0 | 0 |
| Accepted paragraph last | 83 | 18 | 3 | 0 | 0 | 1 | 0 |
| Accepted paragraph alone | 55 | 30 | 19 | 7 | 5 | 2 | 4 |
| Five, no citation requested | 87 | 0 | 17 | 8 | — | — | — |

The position swap yielded zero gains and zero losses in exact supported
answers. With just the accepted paragraph, the reader recovered four of
the 83 previous refusals, including “Russia” for the 2018 World Cup
(`07282166cccebb83`). That arm had privileged access to the reference.
It also failed the output contract 30 times. Shorter context and fewer
distractors changed together.

Removing the citation request recovered eight exact spans versus the
matched five-passage control, including two of the 83 previous refusals.
Nine of the 17 returned spans missed exact agreement. Without a citation
there is no source-support score. Neither ablation proves why the reader
made a particular decision. The design produced 520 historical observations
from 470 distinct prompts.

## Hardware selection

[MacBook Pro 13 measurements](mac13.json) · [MacBook Pro 16 measurements](mac16.json)

Both Macs ran 12 historical prompts per reader, six text and six JSON,
three times after two warmups per pass. Model order alternated. All prompt,
response and re-encoded token hashes matched across both machines in every
repeat. Values below are median elapsed seconds per 12 requests, pooled
per-request median and p95, and the largest observed MLX allocation.

| Machine | Reader | Seconds / 12 | p50 ms | p95 ms | Peak GiB |
|---|---|---:|---:|---:|---:|
| M1 · 13″ | 1.5B | 15.91 | 1,314 | 1,814 | 1.44 |
| M1 Pro · 16″ | 1.5B | 8.75 | 773 | 1,132 | 1.66 |
| M1 · 13″ | 3B | 29.26 | 2,216 | 3,316 | 2.33 |
| M1 Pro · 16″ | 3B | 19.67 | 1,594 | 2,406 | 2.38 |

The M1 Pro reduced elapsed time by **45.0%** and **32.8%**, clearing the
20% selection threshold on both readers. It ran the diagnostics, primary
factorial comparison, schema controls and SmolLM3. The 16″ machine had
32 GiB RAM and 16 GPU cores. The 13″ had 16 GiB and eight GPU cores.
Both were on AC, with low power mode enabled only on the 16″. The 16″ ran
macOS 26.0 and Python 3.11.14. The 13″ ran macOS 27.2 and Python 3.11.15.
Both used MLX 0.33.0, MLX-LM 0.31.3 and Transformers 5.15.1.

System swap in use grew by 989 MiB on the 13″ and 1,815 MiB on the 16″
during the timing test. This is machine-wide activity. As free disk space
fell on the 16″, completing the extra 7B download there would have left
about 4.7 GB. The **separate 7B feasibility arm** therefore ran on the
13″ with the same prompts, token budget and runtime pins. Its throughput
cannot isolate a model-size effect. The two core sizes always ran on the
same machine. The small development test cannot guarantee identical
outputs for every model and every microbatch on another host.

Both exploratory runs began on AC and continued on battery for part of
the run. The three primary stages on the M1 Pro completed on AC. The
following totals include controls and exclude loading, tokenization and
warmups. The [main table](TABLES.md) separately allocates batch time
to individual conditions.

| Stage | Host | Unique calls | Output tokens | Batch seconds | Peak MLX GiB |
|---|---|---:|---:|---:|---:|
| Historical interventions | 16″ | 470 | 1,948 | 230.51 | 1.84 |
| Qwen 1.5B | 16″ | 1,300 | 14,652 | 740.65 | 1.90 |
| Qwen 3B | 16″ | 1,300 | 14,162 | 1,732.57 | 2.83 |
| SmolLM3 | 16″ | 520 | 15,038 | 890.71 | 3.16 |
| Qwen 7B | 13″ | 520 | 4,986 | 2,232.14 | 5.48 |

## Reproducibility and scope

All 4,110 rendered prompts and saved output token sequences were checked
against the local tokenizers. The longest input used 1,155 tokens.
The [replay guide](README.md) covers rebuilding retrieval, checking the
archives, reproducing the paired intervals and loading pinned weights
locally. The original study and deployed application were left unchanged.
See [source attribution](README.md#attribution) for the dataset revision,
article histories and terms.
