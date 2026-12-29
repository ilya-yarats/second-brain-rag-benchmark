# Experiment 2 · Frozen retrieval and passage selection

[Review the 144 paired rows offline in Russian](results/extraction/review.html) · [Scoring report](results/extraction/REPORT.md) · [Per-method results](results/extraction/metrics.json)

The baseline snapshot is commit `d7213844bd15aeff4fa3a9535baf2f1b76ce9b02`. This extension does not rewrite the original logs. The local Qwen reader, MLX versions, temperature, seed and 32-token cap per call follow the first run. Each direct control is regenerated from the original five notes. The original 144 direct responses all matched on replay.

The intervention spends one extra call selecting sentences. Original note titles and ranks stay with the selected text. Both calls see the question. Reference labels are only used for scoring and the explicitly separate diagnostic. Selected IDs refer to real sentences, so a model-generated paraphrase can never become an input fact.

## Which notes reached the reader?

In hybrid search, the strict two-stage reader cited the exact set of visible sources on **14/60** answerable questions. The original rank-based score was **22/60**. In all eight extra matches, the reader received no notes. For example, in a13 the parser rejected the selection and the reader returned `[1]`. The first note happened to be the reference. The new check gives that citation no credit. The joint score stays at **7/60**.

A note is visible when at least one of its sentences reaches the final reader. Completeness requires all reference notes to be visible and cited. Exact set also excludes extra or invalid references. Citation precision counts individual visible reference citations among all parsed citations, once per note per response. The strict hybrid reader made 17 such citations out of 31. Sentence coverage checks the specific reference passages separately.

The [scorecard](results/extraction/metrics.json) stores these results under `visible.direct`, `visible.strict` and `visible.relaxed` for each method. The relaxed parser uses its own selected sentences. The original `comparison` and `sensitivity` fields retain the legacy scores.

The [offline fallback simulation](results/extraction/REPORT.md#offline-fallback-simulation) uses the recorded direct answer on a malformed selection and returns UNKNOWN when the selector abstains. This post-hoc calculation has no measured latency.

## Three checks

1. Score the two stages separately. In hybrid search, 59 of 60 questions had every needed note available. Of those, 15 kept all reference sentences and five of those 15 passed both final checks. Two further answers passed the original joint check despite missing a sentence within a note. Across all 60, four outcomes improved and 13 regressed.
2. Inspect the four originally partial hybrid citations. In a05, a17, c05 and c11, the two-stage method never retained both passages. Supplying the two reference sentences directly restored all four answer strings. Qwen still cited exactly one note each time. The controlled reader can omit part of a chain even with both pieces present.
3. Inspect the ten originally correct hybrid answers with citation errors. Only a03 and c08 recovered with strict selection. In b23 the raw selector printed a letter and prose. The strict parser rejected it. Even the labeled control cited only the duration rule, omitting the note linking the drill to its environment.

The strict format is a limitation of this setup. After the run, a second parser extracted bracketed letters from longer outputs and allowed a single bare letter. It reused the selector traces, reran only 35 changed reader inputs, and recovered part of the loss. Keep its scores separate from the primary comparison. The single sentence key is a reproducible annotation choice. It is not a human gold standard and numeric formatting can change exact-match results.

## Recompute from saved traces

Python 3.11 with the standard library suffices to verify the artifact. Open the HTML from disk for the interactive review. Omit `--check` to regenerate the scorecard and viewer.

```bash
python3 -m unittest -q
python3 passage_score.py --check
python3 passage_view.py --check
```

## Regenerate model outputs on Apple silicon

Follow the original [setup instructions](README.md#reproduce) for the pinned environment and previously verified local assets. The model weights are excluded. Set MODELS to the directory containing the reader and dense folders. The following commands use a fresh output directory and do not touch frozen results.

```bash
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python3 models.py --models "$MODELS" --check-only
OUT=$(mktemp -d)
cp results/extraction/sentences.json "$OUT/"
python3 passage_run.py --models "$MODELS" --out "$OUT"
python3 passage_run.py --models "$MODELS" --out "$OUT" --diagnostic-key "$OUT/sentences.json"
python3 passage_sensitivity.py --models "$MODELS" --folder "$OUT"
python3 passage_score.py --folder "$OUT" --rows "$OUT/rows.json"
python3 passage_view.py --folder "$OUT"
```

Timing varies with the machine and load. The strict comparisons retain all failed rows. These results concern a small synthetic fixture, a single reader and specific prompts. The reader-only reference experiment requires knowledge of the labels and omits contexts with missing evidence.
