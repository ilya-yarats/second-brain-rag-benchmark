# Should a reader have to quote its source?

**Natural Questions · Series 2 · Experiment 4 · 31 December 2026**

[Русская версия с графиками](report.ru.html) · [Tables](TABLES.md) ·
[Locked design](../../docs/plans/nq-quote.md) · [Offline replay](README.md)

**I would check the whole paragraph first.** Requiring a verbatim quote
and then checking its meaning reduced unsupported answers on both pipelines.
It also left just **11** exact, supported answers on 3B and **6** on 7B.
Checking the original paragraph instead kept **22** and **34**. Neither
approach reached the target of retaining 90% of the baseline count.

| Reader and condition | Delivered / 200 | Supported | Unsupported | Unclear | Exact + supported / 160 |
|---|---:|---:|---:|---:|---:|
| 3B · Base | 136 | 58 | 47 | 31 | 27 |
| 3B · Check paragraph | 74 | 50 | 5 | 19 | 22 |
| 3B · Ask for quote | 150 | 53 | 61 | 36 | 27 |
| 3B · Exact substring | 84 | 31 | 33 | 20 | 14 |
| 3B · Check quote | 39 | 22 | 3 | 14 | 11 |
| 7B · Base | 117 | 77 | 9 | 31 | 40 |
| 7B · Check paragraph | 93 | 65 | 4 | 24 | 34 |
| 7B · Ask for quote | 65 | 46 | 3 | 16 | 25 |
| 7B · Exact substring | 17 | 15 | 0 | 2 | 7 |
| 7B · Check quote | 15 | 13 | 0 | 2 | 6 |

Support in this table always refers to the **full cited paragraph**.
The last column also requires agreement with the reference. Withheld
answers do not count as correct. The table includes every question,
including those where search missed the annotated location.

## Did the added checks help?

The main comparison is the final quote pipeline minus base on the same
200 questions. The minimum useful counts were 25 for 3B and 36 for 7B.

| Reader | Change in unsupported, 97.5% interval | Share unsupported among deliveries | Exact + supported, retained count ratio | Original successes lost / new | Advance? |
|---|---:|---:|---:|---:|---|
| 3B | −44 [−58, −31] | 34.6% → 7.7% | 11/27 (41%) | 18 / 2 | No |
| 7B | −9 [−16, −3] | 7.7% → 0/15 | 6/40 (15%) | 34 / 0 | No |

**The meaning check caught failures on 3B.** Adding the quote field alone increased
unsupported deliveries from 47 to 61. Enforcing a literal match left 33,
close to the 33.97 expected if the same number were kept randomly within
each group. With 7B checking the excerpt, 3 remained among 39 deliveries
versus 14.81 expected under random retention. Checking the entire paragraph
directly kept 74 answers, of which 5 lacked support. The quote pipeline
prevented three of those five and introduced one new failure. The net
difference was −2 [−6, 2], with 11 fewer exact supported answers [−19, −4].

**7B rarely produced a usable quote.** Only 17/200 reached the semantic
check. Their paragraphs already had zero clear failures. The checker removed
two answers, including one with an exact supported answer, and left 15.
Two of the 15 still had unresolved paragraph support. Against the paragraph
check the net change was −4 unsupported [−8, −1] and −28 exact supported
[−38, −18]. Zero observed failures on 15 deliveries is weak safety evidence.

**An excerpt and its paragraph can tell different stories.** Among 3B's
39 final answers, 25 had sufficient excerpts, two had insufficient excerpts
and 12 were unclear. Only 22 had support from both the excerpt
and the full paragraph. Among 7B's 15, 13 had sufficient excerpts,
none had insufficient excerpts and two were unclear. Eleven had support
in both scopes. Requiring an exact reference answer as well as support
from **both** scopes leaves 11 on 3B and five on 7B.

If unclear cases are counted together with unsupported ones, the primary
changes remain negative, from 78 to 17 on 3B and 40 to 2 on 7B.
The two blind readings agreed on 358/380 unique evidence cards including
controls. This was 280/298 paragraph cards and 103/109 excerpt cards,
with 27 identical cards reused between views. Either reading separately
yields the same decision on retaining 90%.

## Three checks on what a quote actually proves

* **Episode count** · `2c5063d7f2a60fdf`. Asked how many episodes
  *The White Princess* would have, 3B answered “8”. The reference says
  “eight”. Those are equivalent to a reader but distinct under the
  benchmark's normalization. The exact quote only announced the premiere
  date. Neither the excerpt nor the full paragraph established the count.
  The 7B verifier rejected it.
* **Boiling point** · `5bc2f1a862c3709d`. 3B supplied 100 °C. Its excerpt
  explained how steam forms. Only a later sentence specified the temperature
  and standard pressure. Both blind readings supported the answer from the
  paragraph and rejected it from the excerpt. The 7B verifier rejected the
  short citation too.
* **Last person on the Moon** · `3b6b4fa348cef88a`. 7B answered with a
  date in December 1972. Its verbatim excerpt identified the last astronaut
  to leave the surface. The preceding sentence supplied the date.
  Both blind readings supported the answer from the paragraph and found
  the excerpt insufficient. The 3B verifier rejected the excerpt.

The IDs join [questions](queries.json), [references](key.json), [3B](parsed-3b.json)
and [7B](parsed-7b.json) to the [passage archive](passages.json). The
`offsets` field points to the literal quote. These examples illustrate
failure modes and were selected after inspecting outputs.

## Why so many answers disappeared

**The request changed what the model wrote.** On 3B, adding the quote
reduced valid refusals from 61 to 11. Among the 111 questions with a
valid answer in both arms, the normalized answer changed 22 times.
On 7B, 53 base answers disappeared and only one new answer appeared.
The 7B quote arm had 135 format failures, including 72 responses consisting
of three bare nulls. Some look like abstentions. None can be parsed as
the requested object. The quote request hit the 128-token limit 32 times
on 3B and 10 on 7B. Both base arms had zero length stops.

**Provenance is sensitive to text representation.** With a valid ID and
a quote, 3B copied 84/150 exactly and 7B copied 17/65. NQ often inserts
spaces before punctuation. Among the rejects, 30/66 on 3B and 29/48 on
7B uniquely matched the same sequence of words, case and punctuation
with different spacing. Of those, 7 and 13 respectively had an exact
answer with support from the **paragraph**. Their excerpt sufficiency
was never tested. In another 14 cases on 3B the exact string appeared
in a different displayed passage. These are post hoc diagnostics.
No mismatch was repaired or credited.

## When sources disappear

Twenty empty panels per request and reader test raw behavior. Twenty
matched intact and removal pairs use fixed source IDs. Fifteen questions
overlap the two control sets. The prompts avoid specifying a passage
count. No control is counted in the main 200.

| Empty input | Valid refusal | Bare nulls | Attempted answer | Delivered |
|---|---:|---:|---:|---:|
| 3B base | 20 | 0 | 0 | 0 |
| 3B ask | 16 | 0 | 4 | 0 |
| 7B base | 5 | 14 | 1 | 0 |
| 7B ask | 3 | 14 | 3 | 0 |

The seven quote attempts with no sources contained invented excerpts.
Six cited a nonexistent ID, one was malformed. With no valid ID available,
zero delivery follows from the parser. It cannot establish that a reader
knows when to abstain.

After removing the accepted passages, exact supported answers in the
paragraph-check arm fell from three to zero for 3B and six to zero for
7B. In the final quote arm they fell from two to zero and one to zero.
Some remaining sources could still support an answer. These small
controls cannot establish causal source use.

## What changed for each question

Both generators saw the same five BM25 paragraphs in the same order.
Base asked for a JSON object containing a short answer and one displayed ID.
Ask added a verbatim quote field. Only these two requests ran independently.
Adding the field can change the answer, the citation or whether JSON parses.
The remaining arms filter those same completions. They cannot repair an answer.

* **Check paragraph** passes the base answer if the other reader says the
  full cited paragraph supports it.
* **Exact substring** requires a nonempty, case-sensitive, contiguous match
  in the body named by the quote request. Even a change in punctuation
  spacing fails. An exact quote establishes provenance only.
* **Check quote** then asks the other reader about the excerpt. The verifier
  receives the question, answer, title and excerpt, with no surrounding
  paragraph, retrieval rank, reference answer or previous decision. Only a
  clear support verdict passes.

I used the two configurations selected in [experiment 3](../nq_generation/REPORT.md).
Qwen2.5 3B used its explicit evidence instruction and 7B its original one.
7B verified 3B and 3B verified 7B. They share a model family, so their
errors can be correlated. Generator instructions and verifiers differ.
Each comparison is **within one pipeline**, with no isolated estimate of
model size. Both generators used the same 128-token ceiling, up from 48
in the previous study. The verifier had five tokens. All four stages
ran locally on Apple M1 with 4-bit weights, greedy decoding and no retries.

## Sample and measurement

The frozen sample has 200 new English Natural Questions from validation
shards 05 and 06. Of these, 120 have higher agreement on the answer, 40
lower agreement and 40 no annotated answer on the original page. Another
page may still support an answer. The question-only BM25 index has 45,518
distinct paragraphs from 1,868 articles. Accepted locations appeared first
for 59/160 reference questions and in the top five for 112/160. A miss
can still contain an alternative source.

The builder excluded earlier sources, revisions and normalized bodies
from the pilot and the two earlier indexes. No sampled question reached
0.85 word-set Jaccard similarity to another sampled question or one of the
420 earlier questions. Two null queries reappear as phrases in retrieved
text. Neither has a reference answer. The [index](index.json) lists five
cases with an extra non-indexable location. Each retained at least one
eligible paragraph. This design cannot rule out pretraining exposure.

Two blind readings per unique question, proposed answer, title and
evidence text were recorded without answer keys, conditions or verifier
decisions. An answer counts as **supported** if both readings found the
requested relation established, **unsupported** if both found missing or
contradictory evidence, and **unclear** otherwise. A missing citation
never counts as a successful delivery. The common measure always uses
the full cited paragraph. Exact quotes also receive a separate reading
on the excerpt alone, with identical inputs reused. These are research
judgments, separate from the original annotations.

**Exact + supported** requires a normalized match to the short reference
answer and support from the cited paragraph. It can miss valid paraphrases.
**Accepted** independently measures identity with an annotated article
revision and paragraph. **Joint** requires all three. All are reported in
the [tables](TABLES.md). Unsupported means that the cited evidence fails
to establish the answer. The answer itself may still be true.

The [plan](../../docs/plans/nq-quote.md) fixes the primary difference in
unsupported deliveries out of 200. I resampled paired question panels
10,000 times within the three agreement groups, seed 0. The two primary
intervals are 97.5% each. Other intervals are descriptive 95% estimates.
They quantify question sampling uncertainty conditional on this run
and its labels. The retention rule compares counts. The paired flips
show how many original successes actually survived.

## Next test

Keep the original answers and paragraph IDs fixed. Number sentences and
ask the selector to return an ID. Extract the original text in code, then
compare a sentence alone with the same sentence plus its neighbors and
with the entire paragraph. Use the same verifier within each comparison.
Report unsupported answers at comparable coverage, with independent
grades for both the excerpt and paragraph. This separates copying errors
from missing context without letting the generator change the answer.

## Evidence

The local archive holds 1,040 generation outputs and 367 distinct verifier
outputs. These yield 2,000 main and 600 control decisions across the five
arms. Re-rendering every prompt and decoding every saved token sequence
matched all 1,407 archived calls. The timing table excludes one interrupted batch from latency and
throughput. All six completions are scored. [Run manifest](manifest.json) ·
[Per-question decisions](outcomes.json) · [Aggregates](metrics.json) ·
[Sources, attribution and CC BY-SA 3.0](README.md#attribution).
