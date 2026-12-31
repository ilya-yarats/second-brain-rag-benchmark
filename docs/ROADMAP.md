# Second Brain · Evidence research roadmap

Agreed on 31 December 2026. The aim is a local question-answering system
where a reader can check the evidence, see uncertainty and recognize
conflicting or insufficient sources. Keep a reproducible benchmark, an
explanation of failure modes and a working demonstration as separate
deliverables. Research results do not automatically change the app.

## Milestones

| Work | Question or deliverable | State |
|---|---|---|
| [v1.0.0](../ARCHIVE.md) | 13 controlled experiments on synthetic questions. Keep them as regression tests. | Released |
| [2.1](../results/nq_pilot/REPORT.md) | Distinguish a reference location from support for an answer in a 20-question pilot. | Complete |
| [2.2](../results/nq_200/REPORT.md) | Locate the loss of usable answers across retrieval, generation and verification. | Complete |
| [2.3](../results/nq_generation/REPORT.md) | Compare four readers, response formats and refusal behavior. | Complete |
| [2.4](../results/nq_quote/REPORT.md) | Compare copying quotes with verifying the full passage. | Complete |
| [2.5](../results/nq_sentence/REPORT.md) | Select by ID and compare evidence windows on fixed answers. Neighbors showed no clear primary advantage. [Protocol](plans/nq-sentence.md) | Complete |
| [2.6](../results/nq_search/REPORT.md) | Reranked MiniLM found 143 of 160 development references versus 112 for BM25. | Complete |
| [2.7](../results/nq_final/REPORT.md) | Compare the four frozen pipelines on 500 unused Natural Questions queries. | Complete |
| [v2.0.0](../RELEASE-v2.0.0.md) | Evidence, code, [article](../ARTICLE-v2.pdf), limitations and [offline cases](../results/nq_final/explorer.ru.html). | [GitHub release](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/tag/v2.0.0) |
| [3.1](../results/nq_inpage/REPORT.md) | Searching the visible articles again left top-five hits at 121/160 on new questions. Only three misses were reachable by adding candidates. [Design](plans/nq-inpage.md) | Complete locally |
| [3.2](../results/nq_rerank/REPORT.md) | Reranking twenty fixed candidates raised top-five hits from 136 to 140 of 156 new references with both the trained score and three-way rank fusion. The primary test remained inconclusive. [Design](plans/nq-rerank.md) | Complete locally |
| 3.3 | Compare the baseline and three-way rank fusion on previously unindexed public articles. Set a useful effect size and sample size first. Separately check alternative supporting passages. | Proposed |
| Later | Test transfer to new document types, then assess a private local use case with separate permission. | Future |

## Closing decision for series 2

Series 2 is complete. Against BM25, the combined pipeline produced 18 fewer
unsupported deliveries per 500 (paired 95% interval 9 to 28 fewer) and
11 more exact supported answers per 400 (interval -2 to 25). Sixty of the
remaining 70 retrieval misses still had the right article in view.
The 330/400 annotated hits missed the required 340. Keep the pipeline
for research. The application and its defaults remain unchanged.

The first follow-up tested selection within retrieved pages using
previously untested public questions. Blinded external adjudication of
disputed answers remains open for future answer-level studies.
Private collections and integration into the live app remain separate decisions.

## Original decision criteria for the second series

The 2.4 search found an annotated paragraph in the top five for 112/160
answerable questions. The 7B paragraph check retained 34 of 40 exact,
supported answers by count. These are development observations.

For 2.6 keep the corpus, questions and scoring fixed across retrievers.
Separate top-five hits from support, answer quality, latency and cost.
For 2.7 compare ordinary RAG, the best single change and the combined
pipeline. Target 500–1,000 fresh questions if a suitable public, disjoint
dataset with compatible terms and evidence labels is available. Check
power for uncommon unsupported deliveries before locking the sample.
Specify the sample, comparisons and uncertainty procedure before testing.

| Target for the final comparison | Measurement |
|---|---|
| At least 50% fewer unsupported deliveries | Count per all questions relative to ordinary RAG. Show absolute differences, uncertainty and coverage. |
| At least 90% of baseline exact supported answers | Count ratio and paired gains and losses on questions with references. |
| At least 85% retrieval recall at five | At least one accepted location in the first five per answerable question. |
| Zero delivered answers on empty context | Show raw attempts separately from parser blocks. |
| Repeatable results | Frozen inputs, revisions, decisions, checks and offline replay. |
| Local privacy | Public evidence only in this series. No private notes or hosted inference. |

Keep unclear judgments separate, also showing sensitivity when grouped
with unsupported answers. Compare methods at similar answer volumes.
For a zero baseline count, report absolute counts and do not claim a
relative improvement. Close the second series after 2.7 even if the
targets fail. Document the trade-offs and decide whether any method is
ready for further evaluation. Release, publication, changes to the app,
private evaluation and integration remain separate decisions.

## Candidate architecture

Question → retrieval and ranking → proposed answer with source ID →
evidence selection → support and conflict checks → answer with evidence,
insufficient evidence, or unresolved conflict. Each step needs its own
evaluation. The single-passage studies do not establish multi-source or
conflict handling.
