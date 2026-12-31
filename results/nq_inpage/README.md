# Reproduce the within-article search study

[Results](REPORT.md) · [Design](../../docs/plans/nq-inpage.md) ·
[Sources and licenses](SOURCES.md) · [Offline comparison](explorer.ru.html)

## From recorded observations

Run from the repository root with Python 3.11. These commands work in
a clean archive with the standard library and no network access.

```bash
python3.11 -BS -m nq_inpage.score
python3.11 -BS -m nq_inpage.diagnostics
python3.11 -BS -m nq_inpage.view
python3.11 -BS -m unittest discover -s tests -p 'test_inpage*.py' -q
```

The first command replays all 700 questions, checks the 500 v2 baselines,
and rebuilds the four rankings, stage labels, hit counts, paired changes
and costs. It verifies 22 file hashes against [manifest.json](manifest.json).
The second counts original candidate ranks and computes the best possible
positive test result for newly reachable targets. The third rebuilds
the standalone HTML in memory and checks it byte for byte. Open the
file in a browser and select a question or paste its ID. A link can end
in `#fresh/page/f303e7f76270dc07`. Page history links go to Wikipedia.

### Trace a case

- The [fresh questions](queries.json) have separate [references](key.json).
  The [historical sample](../nq_final/) uses its original IDs.
  The old catalog covers the v2 index. The fresh catalog lists additions
  only. Each maps passage ID to revision, candidate number and body length.
- Each row of [fresh observations](fresh-observations.json) or
  [old observations](old-observations.json) has a dense order with scores,
  a map of cross-encoder scores for the union of candidates, and the full
  local BM25 order. The retained dense prefix has 20 + K entries, up to
  541 or 408 respectively. The inherited `binding.protocol.pool = 100`
  records the v2 retrieval setting. It does not cap the new control.
- [Fresh decisions](fresh-decisions.json) and [old decisions](old-decisions.json)
  contain the four top fives, reference ID, K and full article-pass rank.
  An absent rank means the target was outside that pool or there was no
  reference. A stage of `absent` means the reference revision was missing
  from the baseline five, even if the target was scored lower in the 20.
- Resolve IDs in [fresh passages](fresh-passages.json) or
  [old passages](old-passages.json). These contain all displayed passages
  plus every reference. Only the first locator counts. Check the paired
  gain and loss lists in [fresh metrics](fresh-metrics.json) and
  [old metrics](old-metrics.json).

Replay treats cosine scores, logits and BM25 order as observations.
Recomputing them requires the local source indexes and retrieval assets.

## Full offline check

Rebuild the [source collection](SOURCES.md#local-reproduction) and the
[v2 search cache](../../nq_search/README.md#full-rebuild-with-public-inputs-and-cpu-inference)
before this check. Use the final v2 vectors in `run/v2/search/final/`
and the four pinned files in `run/v2/search/models/`. The `--v2` path
selects the corpus and vectors. Model files always resolve under this
checkout. New passages live in `run/inpage/new.json`. Keep all full
indexes and weights in ignored local directories.

The recorded environment used Python 3.11.15 on macOS arm64, NumPy
2.4.6, ONNX Runtime 1.32.0 and tokenizers 0.22.2. With these files
already present, the following steps neither download nor write results.

```bash
set -e
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python3.11 -B -m nq_inpage.retrieve fresh --v2 run/v2
python3.11 -B -m nq_inpage.retrieve old --v2 run/v2
python3.11 -BS -m nq_inpage.score --v2 run/v2
```

Fresh retrieval encodes the 200 queries and 4,905 new passages. One
passage reached the dense truncation limit. No new query or pair was
truncated. Historical retrieval rechecks the original top 100 cosine
scores and reuses the original 10,000 dense-pool logits. Both runs score
the union of extra pairs in sorted chunks of 2,048 and compare the new
observations exactly. The 15,141 fresh and 35,522 historical extra pairs
are joint counts after deduplication across methods. The final check
rebuilds BM25 and the catalogs from the full articles, including passages
that never reached a top five.

Exact results can depend on CPU, batch shape and software build. On this
machine a repeat run matched both sets of recorded observations. As a
sensitivity check, 2,526 historical extra pairs also had v2 scores from
other retrieval pools. Reusing those earlier values changed 363 logits
by less than 0.000016 each and left all candidate orders unchanged.
The first 20 used the same scores throughout. Elapsed times vary on
replay and are excluded from the equality check on new computations.
