# v2.0.0 · Checking the evidence behind a short answer

[GitHub release and downloads](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/tag/v2.0.0) · [SHA-256 checksums](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/download/v2.0.0/SHA256SUMS)

[Research paper](ARTICLE-v2.pdf) · [Article text](ARTICLE-v2.md) ·
[Open the offline comparison in Russian](results/nq_final/explorer.ru.html) ·
[Full results](results/nq_final/REPORT.md) · [Reproduction](results/nq_final/README.md)

## Decision

The best trade-off we observed paired reranked MiniLM retrieval with a
second reader checking the entire cited paragraph. Across 500 previously
unused questions, the combined system delivered 259 answers versus 266
for BM25. Unsupported deliveries fell from 27 to nine. Another 46
remained unresolved. The primary two-sided paired test gave p = 0.00028.
Exact, supported answers rose from 96 to 107 on 400 reference questions.
That gain has a descriptive 95% interval from -2 to 25.

The [predeclared promotion criteria](docs/plans/nq-final.md) required
340 annotated passages in the first five results. The system found 330.
**Series 2 closes with a research release and no production change.**
The result favors continued evaluation of paragraph verification.
Changing browser defaults or shipping an automatic answer filter would
need a separate decision.

## Seven studies

| Study | Data | Main observation |
|---|---|---|
| [2.1 · Evidence pilot](results/nq_pilot/REPORT.md) | 20 questions, 60 paragraphs | A passage can name the right answer without establishing the requested relationship. |
| [2.2 · End-to-end baseline](results/nq_200/REPORT.md) | 200 questions | Only four proposals reached the verifier. |
| [2.3 · Answer format](results/nq_generation/REPORT.md) | 200 fresh questions plus historical diagnostics | JSON recovered answers and exposed more unsupported claims. |
| [2.4 · Verbatim quotes](results/nq_quote/REPORT.md) | 200 fresh questions | The 7B quote pipeline retained six of 40 exact supported answers by count. |
| [2.5 · Sentence windows](results/nq_sentence/REPORT.md) | Same proposals as 2.4 | Checking the full paragraph retained 34 of 40. |
| [2.6 · Passage ranking](results/nq_search/REPORT.md) | Same index and queries as 2.4 | Reranked MiniLM reached 143/160, versus 112/160 for BM25. |
| [2.7 · Transfer](results/nq_final/REPORT.md) | 500 new questions plus 50 empty controls | The combined system prevented 21 unsupported deliveries and introduced three. |

The final study has 500 distinct questions. Neither repeated conditions
nor the controls enlarge its sample. The earlier [13 controlled studies](ARCHIVE.md)
remain separate regression fixtures. None of their synthetic cases enters
the series 2 headline figures. This release preserves the original project
tree and adds the research packages, evidence, assessments and analysis.

## Try it locally

1. Open [explorer.ru.html](results/nq_final/explorer.ru.html) with a browser.
   Compare any two methods. Filter by outcome or search by a word or key.
   The page embeds the recorded proposals and the relevant passages.
   A revision link opens Wikipedia only when selected.
2. Try [one answer with two different citations](results/nq_final/explorer.ru.html#1eb4b0cff2166049)
   and [a character confused with an actor](results/nq_final/explorer.ru.html#5ef11bcfdd73fb31).
   A withheld proposal remains visible for inspection.
3. To reconstruct the study from its observations, use the commands below
   at the repository root. Python 3.11 and its standard library are sufficient.

```bash
set -e
for study in nq_pilot nq_200 nq_generation nq_quote nq_sentence nq_final
do
  python3.11 -BS -m "$study.score"
done
python3.11 -BS -m nq_final.tables
python3.11 -BS -m nq_final.explorer
```

The last scorer rebuilds the six retrieval rankings in studies 2.6 and
2.7 from saved candidate scores. [Full retrieval rebuild](nq_search/README.md)
and [new inference](results/nq_final/README.md) are separate operations.
Runtime and hardware can affect fresh generation. The optional paper
renderer uses ReportLab 5.2.0. With that package installed, run
`python3.11 -B -m nq_final.paper paper-copy.pdf` in a clean copy of the
project. It refuses to replace an existing output file.

## Provenance and limits

Natural Questions by Google Research and Wikipedia contributors supply
the public English data. The training split used for the last study
may have been seen by models. The 500 questions are disjoint from earlier
project samples under the [documented exclusions](results/nq_final/SOURCES.md).
Each has one annotation. Every target paragraph was available in the
restricted search index. The model families may make correlated mistakes.
The evidence grades reflect two blinded readings and await outside
adjudication. Results cannot establish private-document performance.

Natural Questions material and adaptations use
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Revision links, credits and transformations are recorded in each study.
See the [pilot](results/nq_pilot/README.md), [second](results/nq_200/README.md),
[third](results/nq_generation/README.md), [fourth](results/nq_quote/README.md)
and [final](results/nq_final/SOURCES.md) data records. Studies 2.5 and
2.6 reuse material from 2.4. No model weights, raw source dumps, private
notes or credentials are required for replay.

## Scope and rollback

This research release leaves the web app and stored user data unchanged.
There is no migration. Use the previous checkout or the v1.0.0 tag for the
historical benchmark. The tag and downloadable archive preserve the exact
research snapshot at `aac09d1`. The publication links on main were added
after the snapshot. To verify the ZIP, article and viewer, download all four
assets into one directory and run `shasum -a 256 -c SHA256SUMS`.
