# Search results by cohort

[Interpretation](REPORT.md) · [Protocol](../../docs/plans/nq-v2-release.md)

Only the first locator of each displayed paragraph earns credit. Gains and losses compare top-five hits with BM25. Intervals use paired question resampling within reference groups. MRR@5 assigns zero for a miss. An echo is a retrieved paragraph containing the full normalized question. Echo counts include null questions.

## Development · 160 references

| Search | Top 1 | Top 5 | Hit@5 | MRR@5 | Gains | Losses | Δ [95% CI] | Echoes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 59 | 112 | 70.0% | 0.4971 | 0 | 0 | 0 [0, 0] | 2 |
| MiniLM | 73 | 139 | 86.9% | 0.6173 | 36 | 9 | 27 [15, 39] | 2 |
| Fusion | 68 | 134 | 83.8% | 0.5909 | 22 | 0 | 22 [14, 31] | 2 |
| BM25 + rerank | 77 | 135 | 84.4% | 0.6264 | 26 | 3 | 23 [13, 33] | 2 |
| MiniLM + rerank | 76 | 143 | 89.4% | 0.6466 | 39 | 8 | 31 [19, 44] | 2 |
| Fusion + rerank | 77 | 141 | 88.1% | 0.6419 | 36 | 7 | 29 [17, 41] | 2 |

Exploratory diagnostic. Rows describe BM25 and columns the selected method. Page only means the correct article revision appeared without the annotated paragraph.

| BM25 to selected | Hit | Page only | Page absent |
| --- | ---: | ---: | ---: |
| Hit | 104 | 6 | 2 |
| Page only | 36 | 3 | 1 |
| Page absent | 3 | 4 | 1 |

200 queries over 45,518 paragraphs. The cross-encoder evaluated 6,734 distinct pairs for 12,000 requested slots. Truncated inputs included 5 paragraphs, 0 queries and 0 reranking pairs.

| Recorded work | Seconds |
| --- | ---: |
| bm25_index | 8.49 |
| bm25_search | 109.21 |
| ce_joint | 28.67 |
| dense_index | 2,091.12 |
| dense_queries | 1.13 |
| dense_search | 6.63 |
| hybrid_search | 0.23 |

[Candidates](dev-candidates.json) · [Rankings](dev.json) · [Metrics](dev-metrics.json) · [Run](dev-run.json)

## Transfer · 400 references

| Search | Top 1 | Top 5 | Hit@5 | MRR@5 | Gains | Losses | Δ [95% CI] | Echoes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 130 | 255 | 63.8% | 0.4484 | 0 | 0 | 0 [0, 0] | 4 |
| MiniLM | 174 | 325 | 81.2% | 0.5800 | 90 | 20 | 70 [51, 90] | 4 |
| Fusion | 164 | 307 | 76.8% | 0.5449 | 54 | 2 | 52 [38, 66] | 4 |
| BM25 + rerank | 197 | 303 | 75.8% | 0.5958 | 58 | 10 | 48 [33, 64] | 4 |
| MiniLM + rerank | 206 | 330 | 82.5% | 0.6327 | 87 | 12 | 75 [57, 93] | 4 |
| Fusion + rerank | 202 | 326 | 81.5% | 0.6223 | 80 | 9 | 71 [54, 88] | 4 |

Exploratory diagnostic. Rows describe BM25 and columns the selected method. Page only means the correct article revision appeared without the annotated paragraph.

| BM25 to selected | Hit | Page only | Page absent |
| --- | ---: | ---: | ---: |
| Hit | 243 | 12 | 0 |
| Page only | 70 | 40 | 1 |
| Page absent | 17 | 8 | 9 |

500 queries over 46,708 paragraphs. The cross-encoder evaluated 17,214 distinct pairs for 30,000 requested slots. Truncated inputs included 12 paragraphs, 0 queries and 0 reranking pairs.

| Recorded work | Seconds |
| --- | ---: |
| bm25_index | 1.67 |
| bm25_search | 93.38 |
| ce_joint | 17.39 |
| dense_index | 1,085.61 |
| dense_queries | 1.36 |
| dense_search | 6.26 |
| hybrid_search | 0.04 |

[Candidates](final-candidates.json) · [Rankings](final.json) · [Metrics](final-metrics.json) · [Run](final-run.json)

Joint reranking reuses scores across methods. Recorded wall time on a shared machine includes overlapping work. It cannot be interpreted as latency for one request.
