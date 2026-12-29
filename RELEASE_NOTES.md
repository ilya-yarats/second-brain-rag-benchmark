# Second Brain RAG Benchmark · v1.0.0

**First complete research release.** The release covers all 13 experiments through the 200-question comparison at `9025baf`. It versions the benchmark, its evidence and the offline review tools. The default reader and the recorded study outputs are unchanged from that snapshot.

[Read the article](ARTICLE.md) · [Browse the studies](README.md#experiment-guide) · [Inspect the final comparison](results/capstone/review.html) · [Reproduce](docs/REPRODUCING.md)

## Research decision

Preparing the evidence and selecting citations yielded 71 exact answers with the exact note set on 140 answerable questions. Ordinary RAG produced 10. The strict combined system produced 31 and refused all 60 questions without a unique supported answer. It answered only 32 questions in total, missing the required minimum of 47 exact texts. Keep ordinary RAG as the reference. The prepared output is a candidate for human review.

The [decision rules](EXPERIMENT-13.md#decision-protocol-before-opening-the-new-questions) preceded the final data inspection. The [scorecard](results/capstone/REPORT.md) separately reports extra checks with bare numbers, supplied correct answers and a threshold from Experiment 12.

## What changed since the original comparison

- **Experiments 1–4** separate retrieval coverage, answer text and citation sets. Compare note references, extracted sentences, structured claims and direct sentence IDs on fixed contexts.
- **Experiments 5–9** test prompt copying, changes to the connecting fact, sentence order and rule validity. The checks use fictional examples and local inference.
- **Experiments 10–12** reassign sources to fixed answers and challenge the proposed evidence with contradictory values and paraphrases.
- **Experiment 13** compares five policies on one shared search result per question. Its 200 questions and 450 records are separate from the earlier development data.

## Scoring notes

In [Experiment 2](EXPERIMENT-2.md#which-notes-reached-the-reader), the corrected exact-source count for the strict Hybrid method is **14/60**. The [earlier snapshot](https://github.com/ilya-yarats/second-brain-rag-benchmark/blob/ec5d16c90391ad0e868af662608dd5ee61e8cd6e/results/extraction/REPORT.md) counted eight matches to notes that the reader never saw, giving 22/60. The joint count remains 7/60. Use the `visible` fields in [metrics.json](results/extraction/metrics.json) for the corrected comparison.

In the final study, a separate review of the [recorded replies](results/capstone/observations.json) found that the original reader answered 57 of the 60 cases requiring abstention. A retrieved note was cited in 34 of those 57 replies before citation selection and all 57 afterward. The release tests verify these counts directly. They do not add a fourteenth experiment.

## Package contents and limits

- The source snapshot includes synthetic inputs, labels, saved outputs, scorecards and 13 standalone viewers. The distribution archive also includes a browser entry point, the article as a PDF and checksums.
- Use `python3 -B verify_release.py` with Python 3.11 or later to check saved results without network access. Fresh generation has [separate model requirements](docs/REPRODUCING.md#model-setup). Model weights, environments, caches and personal notes are excluded.
- Repeated conditions share underlying questions. Scores across different datasets, readers and controls do not form one learning curve. Citations reconstructed by a program cannot establish which evidence a model used.
- No service, data migration or deployment is required. To compare with the preceding study snapshot, use revision `9025baf` in a separate checkout. The benchmark data and saved outputs are identical.
