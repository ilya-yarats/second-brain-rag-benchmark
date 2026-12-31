# Series 3.1 · Search again within retrieved articles

Local study on public English Natural Questions and archived Wikipedia only.
No user content, downloads, model services, release or change to the app.
Start from main `6949829`. Leave v2 inputs and weights intact. Discarding the
separate study branch rolls back this work.

## Freeze before scoring

Can a second pass over articles from the first five results bring more
annotated paragraphs into those five slots? The primary comparison uses
new, previously untested questions. Use the v2 transfer cohort as a
separate diagnostic, including all its original failures and successes.
Never select a query or page to revisit from an answer, a reference,
a judged failure or the original source supplied by the dataset.

- Replicate v2 MiniLM with TinyBERT reranking. All 500 queries, all
  46,708 unique passages, original 400 reference and 100 null rows.
  Require identical baseline top fives, 330 reference hits and 60
  page-present misses. This is the sample that motivated the study.
- New panel from the same four cached NQ training shards. Use v2 quota
  exclusions only. Exclude all previously indexed pages, revisions,
  IDs and normalized paragraph texts and earlier questions including
  token-set similarity of 0.85 or higher. One page per question. Take up
  to 160 single short answers and 40 page-specific nulls in SHA-256 order
  of `nq-inpage-v1|<id>`, answers first. Use all eligible if fewer.
  Add the selected pages in hash order of `nq-inpage-pages-v1|<id>` to
  the v2 background index. No query has been tested against these new
  pages here. The source shards have been processed before. The old
  collection provides fixed distractors. No claims about training exposure.
- Both panels use the v2 query-only dense cosine ordering over the full
  index and the same frozen CPU cross-encoder. Score title and body with
  the original question. Break ties by ascending passage ID. The first
  displayed revision URL defines page membership. No use of hidden copies.

## Arms

1. **Baseline.** Cross-encode the top 20 dense candidates and display five.
2. **Within page** (primary). Collect all unique revisions displayed by
   baseline. Score every eligible indexed paragraph on those revisions
   outside the initial 20. Pool with the original 20 and display the
   five highest cross-encoder scores. All five original winners remain
   eligible. Score every query even if its baseline was correct.
3. **Global** (cost control). If the page pass added K candidates, take
   the next K from global dense retrieval instead. Same scoring, same
   original 20 and same five slots. Neighborhood overlap is permitted.
   Match extra pair counts per query. This controls work, not wall time.
4. **Local fusion** (exploratory). On the displayed revisions only,
   rank all their eligible passages by the same cross-encoder and
   separately by BM25 on body text with local document frequencies.
   Combine ranks with equal reciprocal rank fusion (constant 60).
   This can reorder an already scored passage. It also changes the
   selector, so attribute no improvement to search depth alone.

The display budget for every method is five unmodified passages, each
16–180 NQ body tokens, upper bound 900 plus titles. Report actual lengths.
No additional passages, answer generation or context expansion. Reuse
identical pair scores within each query, including the baseline. Keep
unrounded observations. Check pinned assets locally. Separate ranking
from scoring, then join the reference key. Preserve all rankings, scores,
corpus hashes and source coordinates for audit. Keep full indexes and
model weights outside the tracked tree.

## Endpoints and decision

One primary test on the new panel. Compare within-page minus baseline
hit@5 on all reference questions by two-sided exact McNemar at 0.05.
Show gains, losses, top-one hits, MRR@5 (zero for a miss), and descriptive
95% percentile intervals from 10,000 paired question draws with seed zero.
Report the same quantities for global search and local fusion, and compare
page search to its equal-work control descriptively. Do not pool panels.
Null rows have no target, exclude them from hit rates and keep them for
cost and turnover. Count additional scores and show remaining errors.

For diagnosis, split baseline misses by whether the page appeared, then
whether its target was already scored among the original 20. A deterministic
score cannot promote a losing passage by adding candidates. Check this
invariant, account for lost baseline hits and show illustrative real cases.
Distinguish candidate availability from top-five selection and answer quality.

Advance page search to a separate answer-level trial only for a positive
primary difference with p < .05 and more hits than the global control.
Report the historical 85% target as context only. A small or inconclusive
effect does not prove equivalence. Secondary comparisons are exploratory.
Require deterministic offline replay, integrity checks, focused tests,
the project regression gate and independent read-only review.
