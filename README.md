# Second Brain · Question answering and RAG evaluation

[![Live QA service](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/service.yml/badge.svg)](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/service.yml)
[![RAG regression](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/rag-regression.yml/badge.svg)](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/rag-regression.yml)

**An answer can be right for the wrong reason.** One note says that recovery drills run in the Thistle enclave. Another sets a 90-minute grace period there. The reader returned *90 minutes* and cited only the second note. I built a local service to trace that failure from retrieval to the answer a user sees.

[Run the service](service/README.md) · [Compare five HTTP runs](results/service/README.md) · [Inspect the evidence check](service/engine.py) · [Original RAG benchmark](#rag-benchmark)

```sh
git clone https://github.com/ilya-yarats/second-brain-rag-benchmark.git
cd second-brain-rag-benchmark
docker compose up --build -d
```

Open the [local console](http://127.0.0.1:8000) and choose **Two sources**. The CPU reader combines the linked notes before extracting the answer. Copy the trace ID into [Jaeger](http://127.0.0.1:16686) or watch request rates, latency and evidence checks in [Grafana](http://127.0.0.1:3000). The first build downloads the model. No API key is needed.

![The console answers 90 minutes, cites the cleanup and recovery notes, and shows measured latency and the three stages of the request.](results/service/console.png)

On this synthetic fixture, pairing raised exact citation matches from **38 to 42 out of 60**. Only **27** responses matched both the answer and the complete source set. [See the failure cases and measured latency](results/service/README.md). The same 72 questions were used during development. An optional Qwen reader runs locally on Apple silicon.

## RAG benchmark

**When a retrieval system finds every source, can a small model use the evidence?**

Seven retrievers, 60 linked notes and 72 questions. Two of the retrievers feed the same local Qwen reader for 144 recorded answers. The benchmark includes a compatibility check against the [Second Brain starter](https://github.com/ilya-yarats/building-a-second-brain/tree/a7b49faf051ff9d1cae6395985baf191b19a35bd) and runs entirely on fictional data.

**Hybrid search retrieved all required notes for 59 of 60 answerable questions.** The reader matched the reference answer on **26/60** and cited every required note on **22/60**. Only **16/60** passed both the text and exact citation checks. [See where the two scores diverge](results/audit.md#answer-match-and-citation-completeness).

**Would the new reader ship?** [See the failed release check](results/selector-gate.md). The hybrid reader matched the exact source set on 22 questions in both runs. Eight cases improved and eight regressed. The [paired check](#reader-release-check) shows which questions changed and how long each version took.

**Try it in a minute.** [Open the citation audit](results/audit.md) or download [the offline interactive viewer](results/review.html) using GitHub’s Download raw file button. Open the HTML in your browser. No account, network connection, or model is needed.

Start with **b23**. The model answers *90 minutes* but cites a policy about acknowledging alerts within seven minutes. In Hybrid search, deselect [3] and select [1] and [2]. The source set now matches the two steps needed to justify the answer. Switch to BM25 to see how the same question produced a different citation error. Trial edits never change the saved scores.

Across 12 two-source questions, each method retrieved both notes 11 times. The reader never cited both. These counts describe one frozen run on synthetic data.

**[Experiment 2 · What if the model picks supporting sentences first?](EXPERIMENT-2.md)** I kept the same five notes in the same order for each question. On the 60 answerable questions with hybrid search, the count of exact answers with the correct source set fell from **16 to 7**. A more permissive parser brought it to **12**. In a separate check, I supplied both supporting sentences for four partially cited answers. Qwen got all four answers right and cited only one note each time. [Inspect the four cases and the complete results](results/extraction/REPORT.md) or [download the offline viewer in Russian](results/extraction/review.html).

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

**Engineering decision.** Keep BM25 as the low-latency baseline. If coverage of multi-note evidence matters, test two-way fusion first. Adding the linked branch gave no extra complete sets here. One-hop expansion alone pushed relevant notes down on some queries. The reader remains the limiting step under the strict citation metric.

Only two retrieval variants went through generation. The observed difference in fully correct responses is small. Its paired project-bootstrap interval spans zero, from −3.3 to +10.0 percentage points. These data do not establish a general winner.

## Read three failures

- **Missing context · [a23](results/REPORT.md#a23--bridge).** A workshop note assigns uneven wear a *fern stamp*. The missing register maps that stamp to the *contact bench*. Both systems returned the first note alone from this pair. A hit-based metric counts this as success.
- **Incomplete attribution · [a05](results/REPORT.md#a05--bridge).** The reader answered *Juniper shed* correctly. It cited the note assigning a sound label and omitted the directory linking that label to the shed.
- **Scoring boundary · [a01](results/REPORT.md#a01--direct).** The model returned *18 metres* with the right source. The reference says *eighteen metres*. Strict matching rejected it. Inspect the raw predictions before interpreting the rate as factual accuracy.

The [sentence selection experiment](EXPERIMENT-2.md) reuses these questions for a paired comparison. A fresh project-level holdout would help test whether the results generalize. A separate numeric-equivalence metric would quantify formatting errors while preserving the strict baseline.

## Reader release check

Run from a clean checkout with Python 3.11+ and the standard library. No model or network access is needed.

```bash
python3 release_gate.py
python3 release_gate.py --selector
```

The first command passes. It compares the [original answers](results/answers.json) with the separate direct replay in [Experiment 2](results/extraction/run.json). The second command intentionally returns **1**. It compares that replay with sentence selection followed by generation, using the same five ranked notes per question. See the [full decision](results/selector-gate.md).

| Hybrid reader | Direct | With selector | Lost | Gained |
|:--|--:|--:|--:|--:|
| Answer and exact sources | 16/60 | 7/60 | 13 | 4 |
| Exact sources alone | 22/60 | 22/60 | 8 | 8 |
| Reader p95 | 564 ms | 923 ms | — | — |

**Decision.** Keep the direct reader for this fixture. Citation IDs are resolved against the original ranks. Of the selector’s 22 exact source sets, only 14 cited notes that all contributed a visible sentence. [Inspect the selection errors](results/extraction/REPORT.md#format-sensitivity-and-unseen-citations).

**Policy.** Each method must preserve every previously passing answer match, complete citation set, exact source set, joint pass and correct abstention. A fixture with known failures can pass when those failures are unchanged. A new loss blocks the candidate even if another question improves. Reader p95 may rise by at most 10% per method. This conservative review threshold is a project choice. It has no statistical or production SLA interpretation. The p95 is nearest rank over 72 logged times per method. For the two-stage reader each sample adds selection and generation time before taking the percentile. Compare runs on equivalent hardware and settings.

**Evaluate a change.** Run `python3 release_gate.py --candidate run/answers.json --markdown run/decision.md` with a new [reader.py](reader.py) log. The dataset ID, both methods, every case and the exact order of all five context IDs must match. A changed retriever needs a separate benchmark. Exit codes are 0 for pass, 1 for a regression and 2 for invalid input.

The [GitHub Actions workflow](.github/workflows/rag-regression.yml) runs tests, checks the citation audit and posts a decision in the job summary. For a change to the reader, include the synthetic output log at `candidate/answers.json` in the pull request. If the directory is absent, CI checks the archived direct replay. CI never runs the model or measures live latency. To reject a candidate, keep the previous reader and logs and rerun the check on that version.

## Reproduce

### Inspect the saved run on any platform

Python 3.11 and the standard library suffice. No account, model download or API key is needed for these commands.

```bash
python3 -m unittest -v
python3 audit.py --check
python3 inspect_case.py a23
python3 inspect_case.py a05 --method bm25
python3 report.py
python3 chart.py
python3 benchmark.py --out run/lexical
```

The tests rebuild the four lexical rankings, verify both fusion rankings using the recorded dense order, check that each reader saw the correct top five and rescore all outputs. The last command times the lexical methods alone. The report and chart commands regenerate the tracked summaries from the saved logs.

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

**Reader.** Both systems use the [same prompt](reader.py), greedy decoding, a 32-token cap and alternating evaluation order. Exact match compares case-folded word tokens after removing bracketed source indices. Numeric spelling, missing units and extra words matter. Abstention requires UNKNOWN without a citation.

**Answer match and citation completeness.** The scorecard measures text match (`em`) and citation completeness (`citation_complete`) separately on all 60 answerable questions. Completeness counts responses citing every required note, even with extra citations or a text mismatch. The exact set check (`citations`) also rejects extra or invalid references. Both citation checks give 22/60 here. The strict joint score (`grounded`) requires an answer match and the exact set. These checks compare predictions with labels. They cannot establish factual accuracy or whether the cited text supports a claim.

**Timing.** Each retriever warmed up on the full set before ten shuffled passes over all 72 questions. Nearest-rank p50 and p95 cover query processing and ranking, including query encoding, with an in-memory index. Model loading, document encoding and disk I/O are excluded. Reader time covers prompt formatting, tokenization and generation after warm-up. Each reader condition runs once per question. The [raw retrieval log](results/retrieval.json) includes all 5,040 timings. The [reader log](results/answers.json) stores the contexts, outputs and timings. The [machine-readable scorecard](results/summary.json) includes paired intervals and results by question type.
