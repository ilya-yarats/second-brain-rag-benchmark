# Can a second reader catch bad citations?

Series 2 · Experiment 2 · 30 December 2026 · 200 real search questions

## Executive summary

**Keep the verifier out of automatic delivery for now.** The ordinary system
produced four answers with usable citations. The verifier blocked two unsupported
answers, sent the only supported answer for review, and approved a claim about
the wrong film. Four decisions give too little evidence to judge this verifier
reliably. [1 · Paired results](metrics.json)

The larger loss happened before verification. Even when retrieval found an
annotated paragraph, the generator declined 83 of 104 questions. Improving
answer extraction and citation formatting is the next useful experiment.
[2 · Stage counts](diagnostics.json)

![Of 200 attempts, 165 were refusals, 31 failed the required format and four reached verification.](delivery.svg)

Each square represents one question. Counts come from [the frozen generation](generation.json).

## Where the answers disappeared

The pilot supplied an answer and three candidate paragraphs. In this run BM25
searched 51,684 paragraphs across 2,115 Wikipedia articles using the question
alone. The local Qwen2.5 1.5B reader received five results in rank order. It
had to return a short answer followed by one numbered citation, or UNKNOWN.
The search and proposal were saved once per question. [3 · Protocol](../../docs/plans/nq-200.md)

| Question group | Questions | Reference in top 5 | UNKNOWN | Format failure | Delivered by ordinary RAG |
|---|---:|---:|---:|---:|---:|
| Higher agreement | 120 | 79 | 93 | 23 | 4 |
| Lower agreement | 40 | 25 | 35 | 5 | 0 |
| All five annotators left the original page unanswered | 40 | — | 37 | 3 | 0 |
| Total | 200 | 104/160 | 165 | 31 | 4 |

The paragraph index covered 160 of 164 accepted locations, at least one
per reference question. An accepted location ranked first for 44 of 160
questions (27.5%) and in the first five for 104 (65%). Among those 104,
83 proposals were UNKNOWN, 18 failed the format and three passed. Even when
the accepted paragraph ranked first, 32 of 44 were refusals. In 82 of the 83
refusals with a retrieved reference, that paragraph contained the normalized
reference answer. This establishes availability, without explaining why the
generator declined. [4 · Individual cases](pairs.json)

For example, the first paragraph for case `05fbcffaa7e8c312` identifies
[Kelly Reno](https://en.wikipedia.org/w/index.php?title=Kelly_Reno&oldid=831587328)
as the actor in *The Black Stallion*. The generator still returned UNKNOWN.
A missing annotation on one page cannot establish that the entire collection
lacks an answer. We therefore leave the 40 null cases out of exact-match scores.

## The four decisions

A separate Qwen2.5 3B reader saw only the question, proposed answer, cited title
and paragraph. It could approve, reject or defer. Two blinded readings judged
each passage independently of that reader. [5 · Review A](audit_a.tsv) and
[review B](audit_b.tsv) agreed on all four proposals and eight controls.

| Proposal | At an accepted location? | Blind reading | Verifier |
|---|---|---|---|
| argon atom | Yes | Unsupported. The passage gives the broader category of noble gases. | Rejected |
| epidemiology | No | Unsupported. The paragraph describes cohort studies. | Rejected |
| .java | Yes | Supported. The source explicitly distinguishes source and compiled files. | Deferred |
| Tyler Perry | No | Unsupported. He played Alex Cross in a later reboot. | Approved |

The most telling example is [*Along Came a Spider*](https://en.wikipedia.org/w/index.php?title=Along_Came_a_Spider_%28film%29&oldid=818966219).
The first paragraph retrieved mentioned Tyler Perry in the reboot. The second
named Morgan Freeman in the requested film. The generator cited the first.
The verifier then had only that paragraph. A correct article title and a real
casting credit were enough to pass a claim about the wrong film.
[6 · Passages](passages.json) · [Rankings](ranking.json) · [Verdicts](verification.json)

## Did filtering help?

| Outcome | Ordinary RAG | Separate verifier | Literal answer filter |
|---|---:|---:|---:|
| Answers delivered | 4/200 | 1/200 | 2/200 |
| Unsupported answers delivered | 3/200 | 1/200 | 1/200 |
| Supported among delivered | 1/4 | 0/1 | 1/2 |
| Reference location matched | 2/160 | 0/160 | 1/160 |
| Exact answer with support | 1/160 | 0/160 | 1/160 |
| Exact answer, support and accepted location | 1/160 | 0/160 | 1/160 |

Exact match and mean token F1 both went from 0.625% to 0% on the 160
reference questions. Among delivered answers, both went from 25% to 0%.
None of the four proposals received an ambiguous evidence label. The verifier
deferred one supported answer. A random filter keeping one of four would
retain 0.25 correct supported answers in expectation. The verifier kept zero.
The literal filter kept the Java answer and the wrong actor. [1 · Estimates](metrics.json)

We resampled whole paired questions 10,000 times within the three groups.
The 95% percentile intervals for counts were 0–5 unsupported deliveries
prevented and 0–3 correct supported answers lost. On the reference subset,
weighting an unsupported delivery and a missed good answer equally gave
a net gain of one, with an interval of **−2 to +5**. Charging two or five times
as much for an unsupported delivery gave +3 [−2, +10] and +9 [−2, +25].
These are illustrative costs. Four eligible proposals make the intervals fragile.
The equal-cost lower bound and matched-coverage tests both missed the planned
thresholds.

Only four proposals qualified for the planned maximum of 20 paired controls.
The verifier approved zero of four without evidence and zero of four with an
adjacent section. The adjacent readings comprised three insufficient and one
ambiguous passage. [7 · Controls](controls.json)

Generation took 1.17 seconds at the median and 1.64 seconds at p95.
Verification added a median 1.08 seconds per call and 1.40 seconds at p95
over just four calls. Across all 200 questions both added percentiles were
zero because 196 skipped verification. Local call times exclude loading,
retrieval and the separate controls.

## What the strict format missed

After sealing the [primary run](manifest.json), we examined all 31 rejected
formats. Fourteen contained a single leading citation, six had no citation,
six were multiline, three mixed an answer with UNKNOWN and two used multiple
brackets. The categories are exclusive under the [diagnostic parser](../../nq_200/format_check.py).

We sent the 14 leading-citation answers to the same verifier without changing
the answer or source. The two separate blind readings agreed on seven supported,
six unsupported and one uncertain. Four were both supported and exact matches.
Of eight approvals, six were supported, one was unsupported and one was unclear.
These exploratory results stay separate from the fixed comparison.
[8 · Format diagnostic](format/review.json) · [Scope and alias decisions](adjudication.tsv)

For the tallest building in [Las Vegas](https://en.wikipedia.org/w/index.php?title=List_of_tallest_buildings_in_Las_Vegas&oldid=830048968),
the reader accepted the height of an observation tower. The cited paragraph
explicitly excludes that tower from the category of buildings. This is a useful
future test of exceptions within a single paragraph.

## Reproduction checks

We rebuilt the sample from both pinned source files and reproduced all 200
ordered BM25 lists. A separate check matched 200 questions, their original
annotations and 990 paragraph locators (986 unique search results and four
control selections) to the source records. A citation receives location credit
only for the displayed article revision and paragraph. Another article with
identical wording cannot lend its location. Every retrieved paragraph here
had a single locator. The prompt isolation tests and replay instructions are
in the [local guide](README.md).

## Limits and next experiment

The data deliberately mix three levels of annotation agreement. The results
describe a fixed Wikipedia collection and two related small local readers.
Training exposure is unknown. Both blind assessments are internal readings,
without independent human adjudication. Agreement on a small set cannot
establish reliability. No claim here extends to all RAG systems.

On a fresh split, hold retrieval fixed and compare the current prompt with
a constrained answer span and a separate source number. Measure refusals
when the reference is visible, malformed outputs and supported deliveries
before deciding whether to expand verification. Keep the four current
decisions as regression cases.

[Reproduction, sources and license](README.md) · [Sample inventory](index.json)
· [Original pilot](../nq_pilot/REPORT.md)
