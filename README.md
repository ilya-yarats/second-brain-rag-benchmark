# Second Brain · Question answering and RAG evaluation

[![Live QA service](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/service.yml/badge.svg)](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/service.yml)
[![RAG regression](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/rag-regression.yml/badge.svg)](https://github.com/ilya-yarats/second-brain-rag-benchmark/actions/workflows/rag-regression.yml)

**An answer can be right for the wrong reason.** One note says that recovery drills run in the Thistle enclave. Another sets a 90-minute grace period there. The reader returned *90 minutes* and cited only the second note. I built a local service to trace that failure from retrieval to the answer a user sees.

[**Try the live demo**](https://second-brain-rag-lab.vercel.app/) in your browser. No sign-in or setup required. Choose **Two sources** to trace the 90-minute answer back to both notes, then try **No evidence**. The live monitor shows how long retrieval and inference take. Select **Run benchmark** to score answers and citations separately across 72 synthetic questions.

[Run the service](service/README.md) · [Compare five HTTP runs](results/service/README.md) · [Inspect the evidence check](service/engine.py) · [13 RAG experiments](#rag-benchmark) · [Reader regression check](#reader-release-check)

```sh
git clone https://github.com/ilya-yarats/second-brain-rag-benchmark.git
cd second-brain-rag-benchmark
docker compose up --build -d
```

Open the [local console](http://127.0.0.1:8000) and choose **Two sources**. The CPU reader combines the linked notes before extracting the answer. Copy the trace ID into [Jaeger](http://127.0.0.1:16686) or watch request rates, latency and evidence checks in [Grafana](http://127.0.0.1:3000). The first build downloads the model. No API key is needed.

**Benchmark v1.0.0** covers 13 experiments, ending with 200 new synthetic questions. [Read the article](ARTICLE.md) or [download the offline research package](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/tag/v1.0.0). The service demo and its 72-question evaluation are available on `main`.

![The console answers 90 minutes, cites the cleanup and recovery notes, and shows measured latency and the three stages of the request.](results/service/console.png)

On this synthetic fixture, pairing raised exact citation matches from **38 to 42 out of 60**. Only **27** responses matched both the answer and the complete source set. [See the failure cases and measured latency](results/service/README.md). The same 72 questions were used during development. An optional Qwen reader runs locally on Apple silicon.

## RAG benchmark

**Can a local retrieval-augmented generation system give the right answer, cite the evidence and decline when the sources disagree?**

[Read the article](ARTICLE.md) · [Explore the final comparison](results/capstone/review.html) · [Architecture](docs/ARCHITECTURE.md) · [13 experiments](#experiment-guide) · [Release notes · v1.0.0](RELEASE_NOTES.md)

In the [200-question final test](EXPERIMENT-13.md), ordinary RAG returned the right answer with exactly the right sources on **10 of 140** answerable questions. Replacing the citations alone raised that to **44**. Preparing the evidence before generation and replacing citations reached **71**. The strict final check brought the count down to **31**.

The trade-off was clearest on a [cave tour](results/capstone/review.html#case=q141). The children's tour took 35 minutes and the adult tour took 60. The system had the right answer and source for the children. The checker saw a second duration and withheld the answer.

## Try it offline

If you have the release ZIP, extract it and open `START-HERE.html`. From a source checkout, open [the case explorer](results/capstone/review.html) from disk in a browser. The interface is in Russian. Questions, sources, model outputs and written reports are in English. Try [q085](results/capstone/review.html#case=q085) to see a repaired two-note answer, then [q141](results/capstone/review.html#case=q141) to see a correct answer get blocked.

With **Python 3.11+**, run these commands from the repository root. They read the stored results without downloading models or calling an API.

```sh
python3 -B capstone_score.py --check
python3 -B verify_release.py
```

The first command replays the final comparison. The second checks all 13 studies and runs the test suite. [Reproduction guide](docs/REPRODUCING.md)

## Final comparison

One BM25 search per question, five retrieved records, 450 fictional documents and a local 4-bit Qwen2.5 3B Instruct reader. The five policies share two generated drafts per question.

| Policy | Exact text /140 | Text + exact notes /140 | Two-note passes /50 | Correct refusals /60 | Answers given /200 |
|:--|--:|--:|--:|--:|--:|
| Base · ordinary RAG | 52 | 10 | 3 | 3 | 197 |
| Linked · replace citations | 52 | 44 | 11 | 3 | 197 |
| Checked · verify the original draft | 15 | 15 | 7 | 60 | 15 |
| Prepared · select evidence first, then replace citations | **81** | **71** | **18** | 11 | 182 |
| Combined · verify the prepared draft | 31 | 31 | 10 | **60** | 32 |

**Decision.** Keep Base as the reference. Prepared is useful for drafts a person can check. Combined answered only 32 questions. It needed at least 47 exact answers to pass the retention rule fixed before the test. It produced 31.

The 50 two-note questions are part of the 140 answerable ones. The remaining 60 require an uncited `UNKNOWN`. Half lack the requested fact and half have conflicting sources. Text matching requires the unit and rejects extra words. For example, [“22 seconds per image”](results/capstone/review.html#case=q065) missed “22 seconds” despite the right value and source.

[Full scorecard and sensitivity tests](results/capstone/REPORT.md) · [Per-question decisions](results/capstone/observations.json) · [Question and note data](data/capstone.json)

## Architecture

![One search feeds an ordinary draft and an evidence-prepared draft. Citation selection and verification produce five policies. The evaluator compares each output with labels held outside the pipeline.](docs/architecture.svg)

[Follow a question through the code](docs/ARCHITECTURE.md) · [Open the diagram at full size](docs/architecture.svg)

## Experiment guide

Each row links to the design, measured results and a standalone HTML viewer. Some experiments reuse questions or change one fact at a time. Read each score against its own comparison group.

| # | Question | Results | Inspect |
|--:|:--|:--|:--|
| 1 | [Did the reader cite what search found?](EXPERIMENT-1.md) | [Retrieval and answers](results/REPORT.md) | [Viewer](results/review.html) |
| 2 | [Does extracting sentences first help?](EXPERIMENT-2.md) | [Visible sources](results/extraction/REPORT.md) | [Viewer](results/extraction/review.html) |
| 3 | [Should every step carry a citation?](EXPERIMENT-3.md) | [JSON and quotes](results/citations/REPORT.md) | [Viewer](results/citations/review.html) |
| 4 | [Can the reader point to a sentence?](EXPERIMENT-4.md) | [Sentence IDs](results/pointers/REPORT.md) | [Viewer](results/pointers/review.html) |
| 5 | [When does an example become the answer?](EXPERIMENT-5.md) | [Prompt copying](results/examples/REPORT.md) | [Viewer](results/examples/review.html) |
| 6 | [Does the answer follow both facts?](EXPERIMENT-6.md) | [Changes and deletions](results/bridge/REPORT.md) | [Viewer](results/bridge/review.html) |
| 7 | [Does reversing two rules change the answer?](EXPERIMENT-7.md) | [Position effects](results/order/REPORT.md) | [Viewer](results/order/review.html) |
| 8 | [Which version of a rule applies?](EXPERIMENT-8.md) | [Validity periods](results/temporal/REPORT.md) | [Viewer](results/temporal/review.html) |
| 9 | [Can prose supply the dates?](EXPERIMENT-9.md) | [Date extraction](results/prose/REPORT.md) | [Viewer](results/prose/review.html) |
| 10 | [Can we recover sources after answering?](EXPERIMENT-10.md) | [Citation selection](results/posthoc/REPORT.md) | [Viewer](results/posthoc/review.html) |
| 11 | [Do two sources actually disagree?](EXPERIMENT-11.md) | [False approvals](results/verify/REPORT.md) | [Viewer](results/verify/review.html) |
| 12 | [Does the conflict survive a paraphrase?](EXPERIMENT-12.md) | [Meaning and scope](results/meaning/REPORT.md) | [Viewer](results/meaning/review.html) |
| 13 | [Which improvements transfer to 200 new questions?](EXPERIMENT-13.md) | [Final comparison](results/capstone/REPORT.md) | [Viewer](results/capstone/review.html) |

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
| Exact sources by original rank | 22/60 | 22/60 | 8 | 8 |
| Reader p95 | 564 ms | 923 ms | — | — |

**Keep the direct reader for this fixture.** This historical regression check resolves citation IDs against the original ranks. Of the selector’s 22 exact source sets, only 14 cited notes that all contributed a visible sentence. [Inspect the selection errors](results/extraction/REPORT.md#legacy-rank-scoring).

**Policy.** Each method must preserve every previously passing answer match, complete citation set, exact source set, joint pass and correct abstention. A fixture with known failures can pass when those failures are unchanged. A new loss blocks the candidate even if another question improves. Reader p95 may rise by at most 10% per method. This conservative review threshold is a project choice. It has no statistical or production SLA interpretation. The p95 is nearest rank over 72 logged times per method. For the two-stage reader each sample adds selection and generation time before taking the percentile. Compare runs on equivalent hardware and settings.

**Evaluate a change.** Run `python3 release_gate.py --candidate run/answers.json --markdown run/decision.md` with a new [reader.py](reader.py) log. The dataset ID, both methods, every case and the exact order of all five context IDs must match. A changed retriever needs a separate benchmark. Exit codes are 0 for pass, 1 for a regression and 2 for invalid input.

The [GitHub Actions workflow](.github/workflows/rag-regression.yml) runs tests, checks the citation audit and posts a decision in the job summary. For a change to the reader, include the synthetic output log at `candidate/answers.json` in the pull request. If the directory is absent, CI checks the archived direct replay. CI never runs the model or measures live latency. To reject a candidate, keep the previous reader and logs and rerun the check on that version.

## Reproduce

Use the [offline checks](docs/REPRODUCING.md#offline-replay) for a clean review. The [original experiment](EXPERIMENT-1.md) also compares seven search methods and records parity with the [Second Brain starter](https://github.com/ilya-yarats/building-a-second-brain/tree/a7b49faf051ff9d1cae6395985baf191b19a35bd).

### Run retrieval and generation from scratch

Fresh decoding requires the [pinned Apple silicon environment](docs/REPRODUCING.md#model-setup) and local model files. See [the original run](docs/REPRODUCING.md#original-benchmark) or [the two final generation paths](EXPERIMENT-13.md#reproduce). Model weights are excluded.

## Scope

The 13 experiments evaluate short, synthetic English documents. The final set shares wording within 20 themes and uses named sites, numeric values and explicit units. A correct note set cannot establish that the reader used those notes. The results do not estimate performance on a personal archive or live traffic.
