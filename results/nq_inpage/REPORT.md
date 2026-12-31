# Series 3.1 · When the right article is already there

[Explore the cases offline in Russian](explorer.ru.html) ·
[Study plan](../../docs/plans/nq-inpage.md) · [Data and attribution](SOURCES.md) ·
[Reproduce](README.md)

Searching again inside the articles on screen recovered one reference
paragraph and displaced another. **Both searches found 121 of 160
references in the top five.** The second pass required 3.30 times as many
question–paragraph scores in total. We will keep the current search for now.

The most useful observation concerns the 39 misses. The system had
already scored the right paragraph in 30 of them. For example, all five
results for [the airplane black box question](explorer.ru.html#fresh/fusion/ed645af1f97ef57c)
came from the right article. The paragraph that gives the location was
seventh. Checking 28 more passages left it seventh. Changing the ranking
moved it to fourth, although that method lost more cases than it gained
across the sample.

## What we measured

A hit requires the annotated Wikipedia revision and paragraph among the
five displayed results. An alternative passage might also answer the
question. We measured location recovery only. This study generated no
answers and made no judgments about support, accuracy or citation quality.

The main panel contains 200 previously untested English Natural Questions
queries from public training shards. We used 160 with a single short answer
and an indexed reference. The 40 with no annotated answer on their source
page count toward work and result turnover only. Other pages could answer
them. The new questions and 200 pages passed the [overlap checks](SOURCES.md).
We added their 4,905 passages to the 46,708 frozen v2 passages, giving
51,613. The same four source shards were processed earlier. Model exposure
is unknown. These data do not estimate performance on the hidden NQ test
set or on a personal archive.

## New questions

| Method | First | Top five | Gained / lost | Change in hits (95% interval) | MRR@5 | Body tokens, mean / max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original top 20 | 71 | 121 | — | — | 0.5656 | 449.39 / 746 |
| Search within articles | 71 | 121 | 1 / 1 | 0 [−3, +3] | 0.5651 | 453.96 / 758 |
| Search further globally | 74 | 123 | 5 / 3 | +2 [−3, +8] | 0.5821 | 453.29 / 758 |
| Combine local rankings | 68 | 120 | 7 / 8 | −1 [−8, +6] | 0.5500 | 471.23 / 780 |

First and top-five counts use the same 160 questions. Mean reciprocal
rank assigns zero to a miss. Token totals use all 200 questions. Each
change is paired against the original method. Intervals use the 2.5th
and 97.5th percentiles of 10,000 question-level bootstrap draws with seed
zero. With few changes these descriptive intervals are discrete.

The sole planned test compared article expansion with the baseline.
Both hit 75.625%, with a two-sided exact McNemar p of 1.00. The article
pass also trailed the equally sized global expansion by two hits
(2 gains and 4 losses, interval −7 to +3). Four of the five global gains
came from articles missing from the initial five. These secondary
comparisons do not establish a winner. The rule for an answer-level
trial required a positive primary change, p below 0.05 and more hits
than the global control. The intervention failed that rule.

### Where the 39 misses went

| Reference article in first five? | Target rank 6–10 | Rank 11–20 | Outside the initial 20 | Total misses |
| --- | ---: | ---: | ---: | ---: |
| Yes | 19 | 9 | 3 | 31 |
| No | 2 | 0 | 6 | 8 |
| Total | 21 | 9 | 9 | 39 |

Ranks are after the initial reranker. The 121 hits and 30 lower-ranked
references put **151 of 160** targets inside the first candidate pool.
Expanding the displayed articles cannot reach an absent article. Adding
candidates while preserving every original score and tie break cannot
move an existing candidate up. Only three misses met both requirements.
Their new ranks were [1](explorer.ru.html#fresh/page/ae569f5fc4d53987),
[6](explorer.ru.html#fresh/page/59d3c814e85a90d9) and
[99](explorer.ru.html#fresh/page/cb5f79fba466ca1e).

**Post-hoc feasibility check.** Even crediting all three and assuming
zero losses gives 124/160 (77.5%). Three gains and no losses yield a
two-sided exact p of 0.25. Six gains with zero losses would be needed
to cross 0.05. Once the baseline and page scope were known, this sample
could never clear the primary test in the positive direction. That limits
the inference. We cannot conclude that the methods are equivalent.
The [diagnostic script](../../nq_inpage/diagnostics.py) reproduces this
bound. The historical 85% goal belongs to series 2.

### The two decisions that changed the primary count

- [Tropical Storm Washi](explorer.ru.html#fresh/page/ae569f5fc4d53987).
  The query asks when Sendong entered the Philippine area of responsibility.
  Search found the article but skipped the passage giving December 15.
  Both expanded searches put it first after scoring 125 more pairs each.
- [Robert Hardy](explorer.ru.html#fresh/page/f303e7f76270dc07).
  The biography named Cornelius Fudge and ranked fifth. After 147 extra
  pairs the passage ranked twelfth in the article search. Two more
  passages about *Harry Potter and the Cursed Child* entered the five.

The article pass changed the set of displayed passages for 70 of 200
questions, including 17 of the 40 nulls. Unchanged total hits can hide
substantial movement in what a reader would actually see.

## Same question on the v2 sample

[Series 2](../nq_final/REPORT.md) motivated the hypothesis. We kept this
sample separate because the original failures were already known. All
500 original top fives matched, including the 100 null questions. The
following counts use the 400 annotated questions and lengths use all 500.

| Method | First | Top five | Gained / lost | Change in hits (95% interval) | MRR@5 | Body tokens, mean / max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original top 20 | 206 | 330 | — | — | 0.6327 | 455.03 / 781 |
| Search within articles | 201 | 329 | 5 / 6 | −1 [−8, +6] | 0.6252 | 460.12 / 781 |
| Search further globally | 201 | 329 | 6 / 7 | −1 [−8, +6] | 0.6260 | 461.57 / 781 |
| Combine local rankings | 180 | 326 | 15 / 19 | −4 [−15, +7] | 0.5897 | 472.08 / 764 |

Of the 70 misses, 10 lacked the reference article in the initial five.
Five of those targets were still among the 20. Of the 60 misses on a
visible article, 43 had already been scored, including 28 in positions
6–10. Of the 17 newly reached targets, five made the cut, six ranked
6–20 and six ranked lower. Global expansion recovered the same five
and one more.

## What changed between searches

All four methods saw the same question and corpus per panel. Ranking
had no access to the reference key, answer or source article supplied
with a question. Every query ran through every method, including prior
successes. All methods returned five unchanged passages, 16–180 body
tokens each, at most 900 plus titles. Actual lengths varied.

1. **Baseline** retrieves by MiniLM cosine similarity, scores the first
   20 question and passage pairs with TinyBERT and shows the highest five.
2. **Article search** gathers unique revisions from those five. It scores
   all K additional indexed passages on those revisions, keeping the
   original 20 eligible. The first displayed locator determines membership.
3. **Global control** takes the next K cosine results from the full index
   for that query. Both expansions use identical ranking rules. They may
   find the same paragraphs.
4. **Local fusion** ranks only passages on the displayed revisions. It
   combines TinyBERT and body-only BM25 ranks with equal reciprocal rank
   fusion, constant 60. It can reorder existing passages. Five of its
   seven fresh gains were already scored in the original 20.

The original search needed 4,000 pair scores on the new panel.
Each expansion used another 9,204 (median 20.5 per question, maximum
521, zero for 41 queries), for 13,204 in total. The historical figures
were 10,000 plus 22,325 (median 21.5, maximum 388, zero for 89).
These are per-method budgets. We shared identical pairs across methods
during execution. See [new](fresh-run.json) and [historical](old-run.json)
timings for the joint runs. Matching pair counts does not equalize
runtime, input length or the extra BM25 work.

## Next decision

Keep the five slots and test whether an alternative reranker recognizes
the requested fact among the original 20. Include all queries, especially
current successes that might be displaced. Use these panels for diagnosis,
freeze the next comparison and check its attainable effect before a new
independent test. No reader trial or application change follows from 3.1.
