# Series 3.2 · Can we choose a better five from the same twenty?

[Try the offline comparison in Russian](explorer.ru.html) ·
[Study plan](../../docs/plans/nq-rerank.md) · [Data and licenses](SOURCES.md) ·
[Run it locally](README.md)

**Changing the order recovered four additional reference paragraphs
on 156 new questions.** The trained ranker moved seven references into
the first five and pushed three out. A simple combination of three rankings
matched its total without training or scoring individual sentences.

The primary comparison was inconclusive. The paired 95% interval spans
two fewer to ten more hits. Keep the current system and test the cheaper
combination on a larger, document-disjoint sample before adopting it.

## Why the order matters

For [the first issue of Vogue](explorer.ru.html#reserve/learned/8950e59b120f63c3),
the original five results all came from the magazine's article. They
covered related publications, a documentary, the British edition and
the first color cover photograph. The paragraph dating the launch to
1892 was seventh. The trained ranker promoted it to third. The simpler
[combination](explorer.ru.html#reserve/fusion/8950e59b120f63c3) put it eighth.

The opposite happened for [Typhoon Haiyan](explorer.ru.html#reserve/fusion/308652129969882f).
The paragraph naming the time of landfall moved from tenth to fourth with
rank fusion and only to seventh with the learned score. Across the new
questions each method alone found two references the other missed.

[Study 3.1](../nq_inpage/REPORT.md) added more passages from articles
already on screen. The old scores stayed fixed, so an existing sixth-place
passage could never rise. This time we kept exactly the first 20 MiniLM
candidates for every question. All seven methods could change their order.
A hit requires the annotated revision and paragraph in the five displayed
slots. No answers were generated or judged.

## New questions on the existing index

All 156 references count, including five outside the 20 candidates.
Of 151 reachable references, the baseline displayed 136 (90.1%).
Both leading alternatives displayed 140 (92.7%). The main rate across
**all** references went from 87.2% to 89.7%, a gain of 2.56 percentage
points. Forty additional questions had no reference on the annotated
page. They count toward work and turnover only.

| Ranking method | First | Top five | Gained / lost | Change in hits (95% interval) | MRR@5 | Sets changed / 196 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TinyBERT paragraph, baseline | 78 | 136 | — | — | 0.6458 | — |
| MiniLM cosine | 73 | 131 | 7 / 12 | −5 [−13, +3] | 0.6089 | 183 |
| BM25 on the 20 bodies | 45 | 118 | 5 / 23 | −18 [−28, −8] | 0.4676 | 190 |
| Three-way rank fusion | 79 | 140 | 7 / 3 | +4 [−2, +10] | 0.6665 | 152 |
| Best individual sentence | 69 | 134 | 3 / 5 | −2 [−8, +4] | 0.6088 | 138 |
| Mean of paragraph and best sentence | 77 | 136 | 3 / 3 | 0 [−5, +5] | 0.6500 | 77 |
| Learned linear score, primary | 81 | 140 | 7 / 3 | +4 [−2, +10] | 0.6840 | 145 |

All seven gains for each leading method came from a revision already
in the original five. The trained method promoted four targets from sixth,
one from seventh and two from eighth. Of 15 reachable misses, eight
remained below the cutoff. Three previously displayed references also fell
below it. Together with five outside the pool that leaves 16 misses.

The sole prespecified test was the learned score against the baseline.
The two-sided exact McNemar p was **0.34375**. Only ten paired outcomes
changed. Positive change on the 3.1 replay met one condition for advancing,
but the primary test failed the 0.05 criterion. Other comparisons are
exploratory. The tie in counts does not show equivalence. Directly comparing
the learned method with fusion gives a paired interval of −4 to +4 hits.

### Which articles had appeared in training?

The new questions were never tested in this project. Their source
articles already existed in the 46,708-passage v2 index. A paragraph could
have served as a negative example for a different question when training
the linear score. We checked that overlap after fitting.

| Exposure among the 378 training queries | Questions | Baseline | Fusion | Learned | Learned gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference paragraph used as a negative | 22 | 19 | 21 | 21 | 2 / 0 |
| Only another paragraph of that revision | 53 | 43 | 45 | 45 | 3 / 1 |
| No paragraph of that revision | 81 | 74 | 74 | 74 | 2 / 2 |

All four net gains came from the first two groups. The same pattern
appears for fusion, which uses no training labels. The groups differ in
baseline difficulty and were not randomized. These counts cannot identify
the cause of the difference. The learned score has no feature for article
identity, source position or a specific term. It uses eight shared weights.

## Replaying the previous questions

The two hit-count columns below cover separate datasets. The original v2
sample supplied the training pairs. The 3.1 sample was kept out of fitting
and its reference articles were disjoint from the training collection. The known
baseline results on both motivated this experiment.

| Ranking method | Training panel hits / 400 | 3.1 hits / 160 | 3.1 gained / lost | 3.1 change (95% interval) | 3.1 first | 3.1 MRR@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TinyBERT paragraph | 330 | 121 | — | — | 71 | 0.5656 |
| MiniLM cosine | 325 | 126 | 15 / 10 | +5 [−5, +15] | 66 | 0.5495 |
| BM25 | 275 | 108 | 12 / 25 | −13 [−25, −1] | 53 | 0.4574 |
| Three-way rank fusion | 335 | 130 | 13 / 4 | +9 [+1, +17] | 80 | 0.6183 |
| Best sentence | 330 | 125 | 10 / 6 | +4 [−4, +12] | 71 | 0.5743 |
| Mean of paragraph and best sentence | 329 | 124 | 7 / 4 | +3 [−3, +10] | 74 | 0.5814 |
| Learned linear score | 346 | 131 | 14 / 4 | +10 [+2, +18] | 80 | 0.6278 |

The learned method reached 131 of the 151 reachable references on
the 3.1 panel. Fusion reached 130. Both moved the [flight recorder
passage](explorer.ru.html#fresh/learned/ed645af1f97ef57c) from seventh
to fifth. Both lost the [Robert Hardy biography](explorer.ru.html#fresh/learned/f303e7f76270dc07).
The [Sendong paragraph](explorer.ru.html#fresh/learned/ae569f5fc4d53987)
that article expansion found in 3.1 was absent from the twenty, so no
reordering could recover it. The training-set improvement from 330 to
346 is descriptive only.

## Implementation and cost

- The design was fixed in `ce20940`, the pools and baseline opportunities
  in `ed55091`, the fitted weights in `0a77958` and the comparisons in
  `1307f06`. We reproduced all 700 original ordered top fives and added
  196 fixed pools for new questions. All 6,272 permutations retain the
  same 20 IDs per query. Ties use ascending passage ID.
- Rank fusion adds reciprocal ranks with equal weight and constant
  60 for TinyBERT, MiniLM and local BM25. This needs lexical scores
  for twenty bodies and **zero additional neural scores** over the
  baseline. The sentence methods use the existing
  [deterministic sentence boundaries](../../nq_sentence/bounds.py).
  They always return the complete paragraph.
- The [linear ranker](../../nq_rerank/rank.py) uses those three signals,
  best sentence, title and body query-word coverage, length and a numeric
  cue. It standardizes within each question. It learned from 7,182
  reference-versus-other pairs across 378 of the 400 training references.
  Other passages can contain valid answers even when treated as negatives.
- Across the 196 new queries the baseline used 3,920 question–paragraph
  scores. The learned method also required 12,027 question–sentence
  scores, reusing 630 one-sentence paragraphs. That is 15,947 neural
  pair scores in total, about 4.07 times the baseline. Sentence inputs
  are shorter. Pair counts do not measure latency. All methods show
  five unmodified passages up to 900 body tokens plus titles. Average
  lengths on this panel were 440.64 for baseline, 441.45 for fusion
  and 432.33 for learned.
- Mean reciprocal rank at five assigns zero to misses. Turnover measures
  changes in membership, ignoring order. Intervals use 10,000 paired
  question resamples with seed zero and percentile endpoints. See the
  [new](reserve-metrics.json), [replay](fresh-metrics.json) and
  [training](old-metrics.json) records for complete counts, costs and IDs.

## What remains open

A location loss may still leave useful evidence. On the [blood group
question](explorer.ru.html#reserve/learned/33f7103682c19eca), the annotated
paragraph fell from fourth to eighth. Another paragraph in third place
also named Karl Landsteiner and described the discovery. This study did
not decide whether that passage fully answered the question.

The next candidate is a larger paired comparison of the baseline and
three-way fusion on previously unindexed public articles. Specify the
minimum useful gain and sample size first. Audit disagreements for
alternative supporting evidence separately. The current results leave the
reader, application defaults and release unchanged.
