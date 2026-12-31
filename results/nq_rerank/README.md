# Reproduce study 3.2 locally

[Report](REPORT.md) · [Plan](../../docs/plans/nq-rerank.md) ·
[Source selection](SOURCES.md) · [Compare all 896 cases in Russian](explorer.ru.html)

## From the recorded inputs

Run these checks from the repository root with Python 3.11. A clean
archive with no dependencies, weights or network connection is sufficient.

```bash
python3.11 -BS -m nq_rerank.score
python3.11 -BS -m nq_rerank.diagnostics
python3.11 -BS -m nq_rerank.view
python3.11 -BS -m unittest discover -s tests -p 'test_rerank*.py' -q
```

The first command checks all 21 entries in the [manifest](manifest.json)
and the [previous sample bindings](../nq_inpage/manifest.json). It
rebuilds [baseline opportunities](baseline.json), the eight
[learned coefficients](model.json), all 6,272 permutations, counts,
10,000-draw intervals, exact paired tests and [decision](summary.json).
The second checks overlap with training negatives and compares the two
contenders directly. The third checks the HTML byte for byte. Open it
locally to compare every rank and expand the original paragraph texts.
Only explicit clicks on Wikipedia links open an external page.

### Follow a question

1. Choose a key in the [new](queries.json), [replay](../nq_inpage/queries.json)
   or [training](../nq_final/queries.json) query set. The file prefixes are
   `reserve`, `fresh` and `old` respectively.
2. The [new pool](reserve-pool.json) maps each key to 20 MiniLM cosine
   scores and the corresponding TinyBERT logits. The [replay](../nq_inpage/fresh-observations.json)
   and [training](../nq_inpage/old-observations.json) pools take the first
   20 dense entries and their logits from study 3.1. Other scores from
   that study play no role.
3. Look up each passage in [passages.json](passages.json). It stores
   the 15,307 distinct candidates and reference texts needed for replay,
   including unreachable references. The first locator supplies the
   displayed article revision and NQ candidate number. Only material
   in the candidate pool can enter a ranking.
4. In `PANEL-sentences.json`, each array holds the TinyBERT logits for
   one paragraph in [sentence order](../../nq_sentence/bounds.py). See
   [the ranking code](../../nq_rerank/rank.py) for feature extraction
   and estimation. `PANEL-decisions.json` contains every ordering.
   `PANEL-metrics.json` lists all paired changes and question IDs.
   For example, [Vogue](explorer.ru.html#reserve/learned/8950e59b120f63c3)
   is keyed `8950e59b120f63c3` in [these decisions](reserve-decisions.json).

This replay treats neural scores as observations. It recomputes BM25,
features, the fitted coefficients, all orders and every grade. It cannot
establish the validity of the original annotations or exclude pretraining
exposure.

## Check the raw questions and rerun CPU inference

Recreate the [v2 cache](../../nq_search/README.md#full-rebuild-with-public-inputs-and-cpu-inference),
the [3.1 additions](../nq_inpage/SOURCES.md#local-reproduction) and the
[new sampling inputs](SOURCES.md#rebuild-locally) before this step.
The full indexes, public parquet files, vectors and model assets stay
in ignored directories. This run used Python 3.11.15 on macOS arm64,
PyArrow 21.0.0 for sampling and NumPy 2.4.6, ONNX Runtime 1.32.0 and
tokenizers 0.22.2 for retrieval. The following commands work offline
with those files present.

```bash
set -e
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python3.11 -B -m nq_rerank.cohort --v2 run/v2
for panel in old fresh reserve
do
  python3.11 -B -m nq_rerank.observe "$panel" --v2 run/v2
done
python3.11 -BS -m nq_rerank.data --v2 run/v2
python3.11 -BS -m nq_rerank.rank
python3.11 -BS -m nq_rerank.score
```

The `--v2` directory supplies the historical corpus, final vectors and
training shards. The four pinned search assets must be under this
checkout's `run/v2/search/models/`. The additional 3.1 passages are read
from `run/inpage/new.json`.

The observation step reuses the original 700 pools, recomputes the
196 new query vectors and paragraph scores, and scores every new
sentence pair in sorted batches of up to 2,048 pairs with CPU inference
minibatches of 16. It reuses the paragraph logit for a single sentence.
It does not open any reference key. The data check compares all saved
passages to the full indexes. The fit command uses only the v2 training
features and labels. Changing the CPU or runtime can change floating-point
values. A second run here reproduced all observations exactly. Timing
fields in `PANEL-run.json` record the original run and are not compared
with new elapsed times. The optional `--write` flag creates missing
artifacts only. Keep the frozen files for verification.
