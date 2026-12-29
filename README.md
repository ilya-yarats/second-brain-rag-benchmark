# Second Brain RAG Benchmark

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

## Reproduce

Use the [offline checks](docs/REPRODUCING.md#offline-replay) for a clean review. The [original experiment](EXPERIMENT-1.md) also compares seven search methods and records parity with the [Second Brain starter](https://github.com/ilya-yarats/building-a-second-brain/tree/a7b49faf051ff9d1cae6395985baf191b19a35bd).

### Run retrieval and generation from scratch

Fresh decoding requires the [pinned Apple silicon environment](docs/REPRODUCING.md#model-setup) and local model files. See [the original run](docs/REPRODUCING.md#original-benchmark) or [the two final generation paths](EXPERIMENT-13.md#reproduce). Model weights are excluded.

## Scope

This release evaluates short, synthetic English documents. The final set shares wording within 20 themes and uses named sites, numeric values and explicit units. A correct note set cannot establish that the reader used those notes. The results do not estimate performance on a personal archive or live traffic.
