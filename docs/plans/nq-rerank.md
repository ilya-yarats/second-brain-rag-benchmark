# Series 3.2 · Choose five from the same twenty

Local branch from study 3.1 at `acebbe1`. No change to the released app,
retriever, data permissions or service. Public NQ snapshots and pinned
local CPU assets only. Keep raw data and weights outside Git. To roll back,
keep the previous study checkout and omit this branch.

## Freeze before scoring

Can a new ordering of twenty fixed paragraphs recover more annotated
locations in the first five? The two panels of [3.1](../../results/nq_inpage/REPORT.md)
have 48 and 30 initially scored misses respectively. Six gains with no
losses clear a two-sided 5% exact test. Those panels have room for a change,
but the frequency of losses is unknown. Do not equate an attainable effect
with adequate statistical power.

- **Training** uses only the original v2 panel (`old`, 500). Fit a single
  global linear score on the 378 queries with a reference in the 20.
  All results on this panel are in sample.
- **Replay** uses the original 3.1 `fresh` panel (200). No fitting. Both
  prior panels have known results. Require identical dense candidates,
  original pair scores and ordered baseline five for all 700 questions.
- **New queries** (`reserve`, primary) come from unused v2 quota rows on
  already indexed background pages in the same 46,708-passage collection.
  Use four cached training shards, one question per visible revision and
  title. Exclude previous question IDs, source titles and revisions from
  the question sets, and exact or near queries (word-set Jaccard ≥0.85)
  against the 1,320 earlier questions and each other. Recheck v2 annotation
  and first-locator eligibility. Use ascending SHA-256 of
  `nq-rerank-v1|<NQ id>` within groups, up to 200 with a single short
  answer, then up to 40 page-specific nulls. Take all if fewer. Record
  possible exposure to training negatives. No claim of new documents.
  Encode the new questions once with the v2 pipeline and freeze their
  dense top 20 and baseline pair scores before comparing methods.
  Check attainable gains under the baseline before testing the new order.

## Ranking rules

Every method returns a permutation of the same 20 MiniLM candidates.
Show five unchanged paragraphs, at most 900 body tokens plus titles.
Break score ties by ascending passage ID. No extra paragraph, page expansion,
answer, source coordinates or reference key enters scoring features.
Keep the old training labels separate from prediction.

1. Baseline TinyBERT logit for the question against the title and paragraph.
2. Original MiniLM cosine order without a reranker.
3. BM25 on bodies only within the 20, using the existing lexical implementation.
4. Equal reciprocal rank fusion of the three orders above, constant 60.
5. Highest TinyBERT score over individual sentence spans from study 2.5,
   each prefixed by the title. Reuse the paragraph score for a single span.
6. Arithmetic mean of the best sentence and the full paragraph logits.
7. **Primary challenger**. Pairwise logistic ranker with eight features.
   Use the four raw signals (paragraph, cosine, BM25, best sentence),
   fraction of distinct query words in title and body separately,
   body word count, and whether the body contains digits for a question
   beginning when, what year, how many, how much or how old. Standardize
   each feature within the twenty with population SD, zero for constants.
   Each eligible training query contributes 19 reference-minus-other
   differences. Minimize mean logistic loss plus 0.05 times half the
   squared norm, 120 full gradient steps of 0.25 from zero. Round final
   coefficients to nine decimal places. No tuning or refitting.

## Decision

One primary comparison, learned minus baseline on **all** new reference
queries, including those whose target is absent from the twenty. Require
positive change with two-sided exact McNemar p < .05 and positive net
change on replay to advance to independent answer-level testing. No
automatic deployment. The other methods are exploratory. No winner
selection from many tests. Keep panels separate.

Report hits, first place, MRR@5, conditional hit rate given inclusion,
gains, losses, paired percentile intervals (10,000 question draws, seed
zero), number of scores and display turnover. Nulls contribute to work
and turnover only. A match means one exact annotated revision and paragraph,
not a judgment of factual support. Preserve raw observations, training
weights, decisions, evidence, bindings and offline replay. Check the
recorded rankings, test invalid inputs, rerun inference, exercise the
repository gate and obtain independent read-only review.
