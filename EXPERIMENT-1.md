# Experiment 1 · When search finds the evidence, does the answer cite it?

[All predictions](results/REPORT.md) · [Citation audit](results/audit.md) · [Offline viewer](results/review.html) · [Cases](data/cases.json) · [Notes](data/notes.json) · [Method](#method) · [Reproduce](#reproduce)

The original benchmark compares seven ways to search 60 linked notes. Only BM25 and three-way fusion (Hybrid) supply context to the 1.5B reader. The 72 questions split into 60 answerable cases and 12 abstention checks. These are separate from the 200 questions in [Experiment 13](EXPERIMENT-13.md).

**Hybrid search retrieved all required notes for 59 of 60 answerable questions.** The reader matched the reference answer on **26/60** and cited every required note on **22/60**. Only **16/60** passed both the text and exact citation checks. [See where the two scores diverge](results/audit.md#answer-match-and-citation-completeness).

Start with **b23**. The model answers *90 minutes* but cites a policy about acknowledging alerts within seven minutes. In Hybrid search, deselect [3] and select [1] and [2]. The source set now matches the two steps needed to justify the answer. Switch to BM25 to see how the same question produced a different citation error. Trial edits never change the saved scores.

Across 12 two-source questions, each method retrieved both notes 11 times. The reader never cited both. These counts describe one frozen run on synthetic data.

![Out of 60 questions, BM25 and three-way fusion retrieved all required notes for 57 and 59. Each had 26 answer matches and 22 responses citing every required note. Strict passes were 14 and 16.](results/evidence.svg)

## Results

| Search method | All required notes in top 5 | Answer match | All required notes cited | Answer + exact citation set | Correct abstention |
|:--|--:|--:|--:|--:|--:|
| BM25 | 57/60 | 26/60 | 22/60 | 14/60 | 7/12 |
| Three-way fusion | 59/60 | 26/60 | 22/60 | 16/60 | 8/12 |

With three-way fusion, **10 of the 26 matching answers** lacked at least one required citation. In [a05](results/REPORT.md#a05--bridge), the reader named the right shed but omitted the directory that identifies it. The reverse also happened. **Six responses** cited every required note while the text differed. In [a01](results/REPORT.md#a01--direct), the reader used a numeral where the reference spelled out the number.

| Search method | Hit@1 | All@5 | MRR | p95 per query |
|:--|--:|--:|--:|--:|
| Starter log TF | 70.0% | 91.7% | 0.821 | 0.152 ms |
| BM25 | 76.7% | 95.0% | 0.855 | 0.180 ms |
| Weighted text | 53.3% | 80.0% | 0.698 | 0.624 ms |
| Weighted text + one hop | 48.3% | 76.7% | 0.668 | 0.631 ms |
| MiniLM | 83.3% | 95.0% | **0.907** | 9.690 ms |
| BM25 + MiniLM | 76.7% | **98.3%** | 0.874 | 9.573 ms |
| BM25 + MiniLM + linked text | **83.3%** | **98.3%** | 0.902 | 10.302 ms |

**Engineering decision.** Keep BM25 as the low-latency baseline. With five slots, two-way fusion matched three-way fusion on complete sets across all 60 answerable questions. One-hop expansion alone pushed relevant notes down on some queries. Both BM25 and three-way fusion found both required notes in the top five for 11/12 linked questions. With only two slots, [coverage](results/REPORT.md#two-source-questions-by-retrieval-depth) fell to 9/12 and 3/12 respectively. The reader always saw five notes.

Only two retrieval variants went through generation. The observed difference in fully correct responses is small. Its paired project-bootstrap interval spans zero, from −3.3 to +10.0 percentage points. These data do not establish a general winner.

## Read three failures

- **Missing context · [a23](results/REPORT.md#a23--bridge).** A workshop note assigns uneven wear a *fern stamp*. The missing register maps that stamp to the *contact bench*. Both systems returned the first note alone from this pair. A hit-based metric counts this as success.
- **Incomplete attribution · [a05](results/REPORT.md#a05--bridge).** The reader answered *Juniper shed* correctly. It cited the note assigning a sound label and omitted the directory linking that label to the shed.
- **Scoring boundary · [a01](results/REPORT.md#a01--direct).** The model returned *18 metres* with the right source. The reference says *eighteen metres*. Strict matching rejected it. Inspect the raw predictions before interpreting the rate as factual accuracy.

The [integer spelling check](results/REPORT.md#integer-spelling-sensitivity) increases baseline text matches from 26 to 34 out of 60 for both methods. With exact citations, that gives 18/60 for BM25 and 20/60 for Hybrid. All strict scores remain unchanged. Experiments 2–4 reuse these questions. Experiment 5 tests the example-copying hypothesis on 24 new fictional projects with the full local context supplied.

## Method

**Corpus.** Twelve fictional projects each contain five notes and six questions. The topics are transit operations, software reliability and museum conservation. Each project contributes one direct lookup, two paraphrases, one current-versus-retired rule, one question requiring two linked notes and one unanswerable question. Relevance labels and answers live in a separate file. The retrievers see text and links, and the reader receives five numbered texts and a question. The project IDs, reference answer, question type and gold evidence are withheld from the prompt.

Checks on the synthetic data covered link integrity, source spans, ambiguous wording and identifiers. Two queries were clarified during a pilot. The reported run uses the revised fixture throughout. It is a development benchmark with shared vocabulary and short notes. The first experiment has no unseen test set. It does not estimate accuracy on a personal vault or production latency.

**Retrieval.** Each whole note is one document. Log TF sums 1 + ln(term frequency) for matching query tokens. BM25 uses k1 = 1.2 and b = 0.75. Weighted text awards six points for a title substring and up to three occurrences per token in the combined text. The linked variant distributes 35% of each of the two top notes’ original scores across their outgoing neighbors as a bonus, once. The comparison of weighted text with linked text isolates this bonus. Three-way fusion adds the entire linked retriever.

MiniLM uses a single-thread CPU ONNX session, masked mean pooling and unit-normalized vectors. Dense ranking uses cosine similarity. Reciprocal rank fusion sums 1 / (60 + rank) across complete rankings with equal weights. All ties use ascending note ID.

**Scoring.** Hit@k counts questions with at least one relevant result. All@5 requires every relevant note. Recall@5 averages the fraction of relevant notes retrieved per question. MRR uses the full first relevant rank. nDCG@5 uses binary relevance. Only 60 answerable cases enter these metrics. Reader scores use those same 60 cases and a separate abstention denominator of 12.

**Original reader.** Both systems use the [same prompt](reader.py), greedy decoding, a 32-token cap and alternating evaluation order. Exact match compares case-folded word tokens after removing bracketed source indices. Numeric spelling, missing units and extra words matter. Abstention requires UNKNOWN without a citation.

**Answer match and citation completeness.** The scorecard measures text match (`em`) and citation completeness (`citation_complete`) separately on all 60 answerable questions. Completeness counts responses citing every required note, even with extra citations or a text mismatch. The exact set check (`citations`) also rejects extra or invalid references. Both citation checks give 22/60 here. The strict joint score (`grounded`) requires an answer match and the exact set. These checks compare predictions with labels. They cannot establish factual accuracy or whether the cited text supports a claim.

**Timing.** Each retriever warmed up on the full set before ten shuffled passes over all 72 questions. Nearest-rank p50 and p95 cover query processing and ranking, including query encoding, with an in-memory index. Model loading, document encoding and disk I/O are excluded. Reader time covers prompt formatting, tokenization and generation after warm-up. Each reader condition runs once per question. The [raw retrieval log](results/retrieval.json) includes all 5,040 timings. The [reader log](results/answers.json) stores the contexts, outputs and timings. The [machine-readable scorecard](results/summary.json) includes paired intervals and results by question type.

## Reproduce

Run the following checks from the repository root using Python 3.11 or later. They use the saved logs and the standard library.

```sh
python3 -B audit.py --check
python3 -B -m unittest -q tests.test_core tests.test_report tests.test_audit
python3 -B inspect_case.py b23
```

For fresh inference, start with the [pinned environment](docs/REPRODUCING.md#model-setup) and the [original benchmark commands](docs/REPRODUCING.md#original-benchmark). The guide also covers [the citation viewer](docs/REPRODUCING.md#original-viewer) and [starter compatibility](docs/REPRODUCING.md#starter-compatibility).
