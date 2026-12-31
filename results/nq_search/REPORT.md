# Finding a useful paragraph within the right article

[Six search methods and transition counts](TABLES.md) · [Design](../../docs/plans/nq-v2-release.md) ·
[Reproduction](../../nq_search/README.md) · [Final answer study](../nq_final/REPORT.md)

## Development on study 4's retrieval task

For the question about the filming location of
[Pete's Dragon](https://en.wikipedia.org/w/index.php?oldid=837925152),
all five BM25 results came from the right article. None was the paragraph
identified by the annotators. Reranked MiniLM also gave five results from
the same article, putting the accepted passage first. The reverse happened
on the [space station question](https://en.wikipedia.org/w/index.php?oldid=806438749).
The annotated passage fell from rank two to outside the displayed five.
Look up `05e1a869bf98018c` and `2e65b86171360587` in the
[rankings](dev.json) and [source records](dev-evidence.json).

The development comparison kept the 45,518 paragraphs and all 200 queries
from study 4. BM25 reproduced every previous top-five list in order.
We counted the first accepted revision and paragraph among the five results
for the 160 questions with a reference. The 40 page-specific nulls stayed
in the search records. No retriever saw the expected answer or a label.

We selected **MiniLM with TinyBERT reranking** by the rule fixed in
`049be22`, and recorded the choice at `dc93b36` before the six-way transfer comparison.
The separate baseline BM25 prompts were already sealed.
It found 143/160 passages (89.4%) versus 112/160 (70.0%) for BM25.
It added 39 hits and lost eight, a net gain of 31 with a descriptive 95%
paired interval of 19 to 44. Selection among alternatives on this sample
makes the observed advantage optimistic as an estimate of future gains.
Plain MiniLM found 139. The extra reranking step contributed four net
hits over MiniLM here. Its added deployment cost needs a separate decision.

A closer look after scoring showed that **36 of the 39 gains came from
questions where BM25 had already found the right page**. Of 160 reference
questions, 40 had the page without the required paragraph and eight lacked
the page in the top five. This diagnostic uses the first displayed locator
for each paragraph. A different paragraph may contain valid evidence too.

## Transfer to separate questions

On the [500-question transfer cohort](../nq_final/SOURCES.md), the annotated
paragraph appeared in the top five on **330/400** reference questions for
reranked MiniLM and **255/400** for BM25. The net difference was 75 hits
[57, 93], or 18.75 percentage points. The observed 82.5% fell ten hits
short of the 340/400 target. No method reached that target.
We made no change to the chosen method after the transfer comparison.

| What changed from BM25 | Questions |
|---|---:|
| Both found the reference | 243 |
| Reranked MiniLM alone found it | 87 |
| BM25 alone found it | 12 |
| Both missed it | 58 |

Of 87 gains, 70 had the right revision somewhere in the BM25 top five.
All 12 losses still had that revision in the new top five. Among the 70
remaining misses for the selected method, 60 had the right page in view.
A useful next test is to search neighboring paragraphs on retrieved pages
while keeping five display slots and the same total context budget.

The second ranking stage increased MiniLM top-five hits from 325 to 330
and first-place hits from 174 to 206. The experiment varies retrieval and
reranking together for the answer reader, so it cannot tell us how much
the reranker alone mattered for answers. A cheaper dense-only pipeline
deserves a direct comparison before adoption.

## Boundaries of the result

Both searches saw only question text and indexed paragraphs with titles.
The [source rules](../nq_final/SOURCES.md) exclude earlier pages, IDs and
paragraphs. Full normalized questions occurred in at least one displayed
paragraph on two development and four transfer queries per method. All
six cases were page-specific nulls. They remain in the all-query study
records and have no effect on reference-only retrieval rates. Model pretraining exposure
is unknown. The page set deliberately contains all reference paragraphs.

BM25 matched all 500 independent top-five panels used by the baseline
reader, including order. The [recorded costs](TABLES.md) include indexing
and search on a shared machine. The transfer reranker evaluated 17,214
distinct pairs across three methods. Summing the reranking time with
generation time would misstate end-user latency. No hosted inference was
used. Full rebuild instructions pin the [retrievers and settings](../../nq_search/README.md).

Natural Questions and Wikipedia passages are used and adapted under
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
See [development sources](../nq_quote/README.md) and
[transfer sources](../nq_final/SOURCES.md) for credit, revision links
and transformations.
