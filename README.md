# Second Brain · RAG benchmark

**When a retrieval system finds every source, can a small model use the evidence?**

**[Series conclusion · 200 new questions, 450 new documents](EXPERIMENT-13.md)** Ordinary local RAG returned **10/140** correct answers with exactly the right notes. Replacing only the references raised that to **44/140**. Preparing the evidence and reassigning references reached **71/140** before the final check. The combined system kept **31/140** and abstained on all **60/60** questions with missing or conflicting evidence. It failed the predeclared answer-retention test. Keep the ordinary reader as the reference and treat the prepared answers as drafts for inspection. [Compare every case offline](results/capstone/review.html) · [Scores, costs and paired differences](results/capstone/REPORT.md).

The original fixture has seven retrievers, 60 linked notes and 72 questions. Two retrievers supply the contexts for 144 original answers and follow-up experiments with local Qwen readers. Experiment 5 uses 120 new notes and 192 new questions. Experiments 6 and 7 revisit the original 12 two-source questions. Experiment 8 tests the original 12 questions with competing rule versions. Experiment 9 adds 60 paragraphs split between development and held-out testing. Experiment 10 reuses the original 72 questions and the saved sentence-mode answers from Experiment 4. Experiment 11 checks citation pairs from Experiment 10 and adds 20 new questions with competing reports. Experiment 12 compares wording changes on 16 new questions. The benchmark includes a compatibility check against the [Second Brain starter](https://github.com/ilya-yarats/building-a-second-brain/tree/a7b49faf051ff9d1cae6395985baf191b19a35bd) and runs entirely on fictional data.

**Hybrid search retrieved all required notes for 59 of 60 answerable questions.** The reader matched the reference answer on **26/60** and cited every required note on **22/60**. Only **16/60** passed both the text and exact citation checks. [See where the two scores diverge](results/audit.md#answer-match-and-citation-completeness).

**Try it in a minute.** [Open the citation audit](results/audit.md) or download [the offline interactive viewer](results/review.html) using GitHub’s Download raw file button. Open the HTML in your browser. No account, network connection, or model is needed.

Start with **b23**. The model answers *90 minutes* but cites a policy about acknowledging alerts within seven minutes. In Hybrid search, deselect [3] and select [1] and [2]. The source set now matches the two steps needed to justify the answer. Switch to BM25 to see how the same question produced a different citation error. Trial edits never change the saved scores.

Across 12 two-source questions, each method retrieved both notes 11 times. The reader never cited both. These counts describe one frozen run on synthetic data.

**[Experiment 2 · What if the model picks supporting sentences first?](EXPERIMENT-2.md)** With the same five notes, Hybrid fell from 16 to 7 joint passes out of 60. The revised check counts only sources shown to the final reader. Eight accidental matches in the [original release](https://github.com/ilya-yarats/second-brain-rag-benchmark/blob/ec5d16c90391ad0e868af662608dd5ee61e8cd6e/results/extraction/REPORT.md) came from empty selections. The exact set count falls from 22 to 14. The joint score stays at 7. A more permissive selection parser yields 12 joint passes. [Inspect four cases with a missing citation](results/extraction/REPORT.md) or [download the offline viewer in Russian](results/extraction/review.html).

**[Experiment 3 · Does a citation on every step help?](EXPERIMENT-3.md)** On the 12 two-source questions, Qwen2.5 3B gave the right answer and exact sources **4 times with a JSON list and once with JSON steps** under Hybrid. Under BM25 the counts were **5 and 1**. Both successful step responses cited note headers in place of evidence from the body. Only four step responses per method met the schema. [See the paired results](results/citations/REPORT.md) or [compare responses offline](results/citations/review.html).

**[Experiment 4 · Can a reader point to the evidence?](EXPERIMENT-4.md)** On c24 the notes describe a shipping route on an embroidered map without specifying its length. Hybrid 1.5B answered *12 metres* and cited a note about textile damage. Changing two formatting examples in the prompt changed the answer to *47 litres*. On the broader Hybrid test, 3B improved from 10 to 18 joint passes out of 60 when asked for sentence numbers. All 18 came from single-note questions. It matched the answer on 8/12 two-note questions but never selected both sources. [Compare the same question across Experiments 2–4](results/pointers/review.html) or [inspect the new paired tests](results/pointers/REPORT.md).

**[Experiment 5 · How often does a reader copy an example?](EXPERIMENT-5.md)** On 192 new questions the original prompt's example phrases appeared as complete answers 2 times on 1.5B and 6 times on 3B. Every one had a citation. Replacing the examples changed the cited note set on 35 and 38 questions. A narrow check blocked the literal copies. Two answerable cases on 3B became refusals. [See the trade-offs](results/examples/REPORT.md) or [inspect all eight prompts per question](results/examples/review.html).

**[Experiment 6 · Does the answer follow both sources?](EXPERIMENT-6.md)** Change the connecting fact, swap the two answers in the lookup, then do both. Direct 1.5B tracked all four versions on 0/12 questions and 3B on 1/12. In that single case the filter color followed both edits, but the reader never cited the note identifying the microscope. [Inspect the interventions](results/bridge/REPORT.md) or [compare individual edits offline](results/bridge/review.html).

**[Experiment 7 · Does rule order matter?](EXPERIMENT-7.md)** Reversing two sentences changed the direct answer in 26/48 pairs on 3B. When the correct rule was first the reader matched 13/48 texts. When it was last it matched 31/48. A lexical filter improved accuracy on these specially constructed rules but never triggered on the original 72 Hybrid contexts. [See the paired results](results/order/REPORT.md) or [try both orders offline](results/order/review.html).

**[Experiment 8 · Which rule applies?](EXPERIMENT-8.md)** With both versions available, each direct reader mentioned the current value in all 12 original cases. Removing just the current record led 1.5B to return the retired value in **10/12** cases and 3B in **4/12**. On structured rules, a date and status check stopped all 48 missing or ambiguous cases before generation. [See the trade-offs](results/temporal/REPORT.md) or [change dates and versions offline](results/temporal/review.html).

**[Experiment 9 · When do the dates in a paragraph actually apply?](EXPERIMENT-9.md)** Each model recovered both endpoints in 13/24 held-out paragraphs. Adding a scan date dropped both to 8/24. English time expressions with a checked 3B fallback scored 21/24 and 19/24. One extra day slipped through even though all three date queries for that policy passed. [Inspect the intervals](results/prose/REPORT.md) or [compare the methods offline](results/prose/review.html).

**[Experiment 10 · Can citations be recovered after answering?](EXPERIMENT-10.md)** On 3B Hybrid, the text stayed fixed. Choosing linked sentences after generation raised joint passes from 18 to 28 out of 60 and from 0 to 8 on the 12 two-note questions. Exact note sets alone fell from 43 to 36. In a separate check, the same selector returned both expected note IDs for 40 of 48 deliberately wrong proposals. [Inspect the scores](results/posthoc/REPORT.md) or [compare the four methods offline](results/posthoc/review.html).

**[Experiment 11 · When do two reports contradict each other?](EXPERIMENT-11.md)** A word-overlap check caught all 40 false approvals from Experiment 10. On new material it kept 39/40 supported answers and blocked 51/60 unsafe approvals. It explicitly recognized 15/20 real conflicts. Changing just *class* to *category* exposed a missed contradiction about a projector loan. [Compare the checks](results/verify/REPORT.md) or [inspect the two loan periods](results/verify/review.html#case=h09&variant=conflict).

**[Experiment 12 · Does a conflict survive a paraphrase?](EXPERIMENT-12.md)** On 16 new questions, a verifier had to flag a real contradiction and accept a similar rule for a different subject in both orders. Word overlap passed **12/16** with the original terms and **1/16** after replacing one subject with a synonym. With the sentence rewritten, testing each rule separately gave 1.5B **3/16** and 3B **0/16**. An exploratory 3B threshold fitted on other questions recovered **5/16**. [See the trade-offs](results/meaning/REPORT.md) or [switch between wordings offline](results/meaning/review.html).

[Full scorecard and every prediction](results/REPORT.md) · [Cases](data/cases.json) · [Notes](data/notes.json) · [Method](#method) · [Reproduce](#reproduce)

![Out of 60 questions, BM25 and three-way fusion retrieved all required notes for 57 and 59. Each had 26 answer matches and 22 responses citing every required note. Strict passes were 14 and 16.](results/evidence.svg)

## What changed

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

## Reproduce

### Inspect the saved run on any platform

Python 3.11 and the standard library suffice. No account, model download or API key is needed for these commands.

```bash
python3 -m unittest -v
python3 audit.py --check
python3 passage_score.py --check
python3 passage_view.py --check
python3 citation_score.py --check
python3 pointer_score.py --check
python3 example_score.py --check
python3 bridge_score.py --check
python3 order_score.py --check
python3 temporal_score.py --check
python3 prose_score.py --check
python3 posthoc_score.py --check
python3 verify_score.py --check
python3 meaning_score.py --check
python3 capstone_score.py --check
python3 inspect_case.py a23
python3 inspect_case.py a05 --method bm25
python3 report.py
python3 chart.py
python3 benchmark.py --out run/lexical
```

The tests and offline checks rebuild the four lexical rankings, verify both fusion rankings using the recorded dense order, check that each reader saw the correct top five and rescore all outputs. The last command times the lexical methods alone. The report and chart commands regenerate the tracked summaries from the saved logs.

See [Experiment 3](EXPERIMENT-3.md#reproduce) for the optional second model and JSON prompts and [Experiment 4](EXPERIMENT-4.md#reproduce) for sentence numbering and example changes. [Experiment 5](EXPERIMENT-5.md#reproduce) reuses both readers on the new fixture. [Experiment 6](EXPERIMENT-6.md#reproduce) runs paired edits and deletions with the same readers. [Experiment 7](EXPERIMENT-7.md#reproduce) swaps whole sentences within those edited notes. [Experiment 8](EXPERIMENT-8.md#reproduce) varies rule status, validity periods and edit dates. [Experiment 9](EXPERIMENT-9.md#reproduce) recovers periods from ordinary paragraphs. [Experiment 10](EXPERIMENT-10.md#reproduce) selects evidence for frozen answers. [Experiment 11](EXPERIMENT-11.md#reproduce) verifies candidate answers against competing reports. [Experiment 12](EXPERIMENT-12.md#reproduce) changes wording while retaining the same two quantities. [Experiment 13](EXPERIMENT-13.md#reproduce) evaluates the integrated system on a fresh shared corpus.

The replay tests cover CPython 3.11–3.14. The lexical scorers add term scores in query order to preserve the original 3.11 rounding behavior. A change in floating-point summation affected three rankings below the top five. The stored predictions, timings and scores are unchanged.

### Rebuild the citation viewer

Run the following commands from the repository root with Python 3.11+, Node.js and npm. Only the build needs TypeScript. The resulting HTML embeds the validated public notes, labels and model outputs and has no external dependencies.

```bash
python3 audit.py
npm ci --prefix review --ignore-scripts
npm run build --prefix review
npm run check --prefix review
```

The [audit](audit.py) replays the stored rankings and verifies each model context before exporting any results. The [TypeScript viewer](review/review.ts) resolves citations against that run’s ranked context. Try a05 for a partial citation, a23 for missing context and a01 for a strict wording mismatch. The review checks the labeled note set, leaving semantic judgment to the reader.

### Run retrieval and generation from scratch

Tested with Python 3.11.14 on an Apple M1 Pro. The full reader uses MLX on Apple silicon. Create a dedicated model directory. The initial download is approximately 1 GB. [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) and [Qwen2.5 1.5B Instruct, 4-bit](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/tree/8b403126fc14f14cfc99bb4cfa72ecbc129ea677) are pinned by revision and file checksum in [models.py](models.py). Model weights stay outside version control.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-macos.txt
python models.py --models models
python models.py --models models --check-only
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
python benchmark.py --models models --repeats 10 --out run
python reader.py --models models --out run
python report.py --out run
```

Open `run/REPORT.md` alongside [the published run](results/REPORT.md). Model kernels, device load and runtime versions can change timings or greedy decoding near a tie. The run folder is ignored by Git. Keep the model cache and the full logs from the same run together when reproducing the experiment.

### Verify compatibility with Second Brain

The integration test renders the fictional notes as Markdown and wiki links in a temporary vault. It checks the pinned upstream script checksum before executing it on that vault. **All 60 top-five lists and first relevant ranks matched** the local log-TF implementation. Only this baseline is a parity test. Other retrieval designs below are experiments on the same public fixture.

```bash
git clone https://github.com/ilya-yarats/building-a-second-brain.git run/starter
git -C run/starter checkout --detach a7b49faf051ff9d1cae6395985baf191b19a35bd
python3 compare_starter.py run/starter/profiles/agentic/overlay/scripts/retrieval_eval.py
```

## Method

**Corpus.** Twelve fictional projects each contain five notes and six questions. The topics are transit operations, software reliability and museum conservation. Each project contributes one direct lookup, two paraphrases, one current-versus-retired rule, one question requiring two linked notes and one unanswerable question. Relevance labels and answers live in a separate file. The retrievers see text and links, and the reader receives five numbered texts and a question. The project IDs, reference answer, question type and gold evidence are withheld from the prompt.

The AI-assisted synthetic fixture was checked for link integrity, source spans, ambiguous wording and identifiers. Two queries were clarified during a pilot. The reported run uses the revised fixture throughout. It is a development benchmark with shared vocabulary and short notes. There is no unseen test set or claim about a personal vault, customer traffic or production latency.

**Retrieval.** Each whole note is one document. Log TF sums 1 + ln(term frequency) for matching query tokens. BM25 uses k1 = 1.2 and b = 0.75. Weighted text awards six points for a title substring and up to three occurrences per token in the combined text. The linked variant distributes 35% of each of the two top notes’ original scores across their outgoing neighbors as a bonus, once. The comparison of weighted text with linked text isolates this bonus. Three-way fusion adds the entire linked retriever.

MiniLM uses a single-thread CPU ONNX session, masked mean pooling and unit-normalized vectors. Dense ranking uses cosine similarity. Reciprocal rank fusion sums 1 / (60 + rank) across complete rankings with equal weights. All ties use ascending note ID.

**Scoring.** Hit@k counts questions with at least one relevant result. All@5 requires every relevant note. Recall@5 averages the fraction of relevant notes retrieved per question. MRR uses the full first relevant rank. nDCG@5 uses binary relevance. Only 60 answerable cases enter these metrics. Reader scores use those same 60 cases and a separate abstention denominator of 12.

**Original reader.** Both systems use the [same prompt](reader.py), greedy decoding, a 32-token cap and alternating evaluation order. Exact match compares case-folded word tokens after removing bracketed source indices. Numeric spelling, missing units and extra words matter. Abstention requires UNKNOWN without a citation.

**Answer match and citation completeness.** The scorecard measures text match (`em`) and citation completeness (`citation_complete`) separately on all 60 answerable questions. Completeness counts responses citing every required note, even with extra citations or a text mismatch. The exact set check (`citations`) also rejects extra or invalid references. Both citation checks give 22/60 here. The strict joint score (`grounded`) requires an answer match and the exact set. These checks compare predictions with labels. They cannot establish factual accuracy or whether the cited text supports a claim.

**Timing.** Each retriever warmed up on the full set before ten shuffled passes over all 72 questions. Nearest-rank p50 and p95 cover query processing and ranking, including query encoding, with an in-memory index. Model loading, document encoding and disk I/O are excluded. Reader time covers prompt formatting, tokenization and generation after warm-up. Each reader condition runs once per question. The [raw retrieval log](results/retrieval.json) includes all 5,040 timings. The [reader log](results/answers.json) stores the contexts, outputs and timings. The [machine-readable scorecard](results/summary.json) includes paired intervals and results by question type.
