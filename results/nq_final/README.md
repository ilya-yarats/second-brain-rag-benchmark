# From saved observations to paired decisions

[Study 7 results](REPORT.md) · [Questions and sampling](SOURCES.md) ·
[Study 6 retrieval](../nq_search/REPORT.md) · [Locked design](../../docs/plans/nq-final.md) ·
[Interactive comparison, Russian](explorer.ru.html)

## Recompute on a laptop

Start at the repository root in a fresh copy of the archive. Python 3.11
with its standard library is sufficient. The commands below make no
network requests and use neither model weights nor personal data.

```bash
python3.11 -BS -m nq_final.score
python3.11 -BS -m nq_final.tables
python3.11 -BS -m nq_final.explorer
python3.11 -BS -m unittest discover -s tests -p 'test_final*.py' -q
python3.11 -BS -m unittest discover -s tests -p 'test_search_v2*.py' -q
```

The first command rebuilds all six rankings on both cohorts from the
[candidate scores](../nq_search/), enforces the development choice, and
checks the input hashes against [the observation manifest](manifest.json).
It reconstructs message hashes, reply parsing, source numbers, verifier
requests, blind card IDs, 2,100 [decisions](decisions.json), paired
counts, 10,000 stratified resamples and [all metrics](metrics.json).
The next two rebuild the count tables and the standalone viewer. Open the HTML file directly.
For a particular question append `#` followed by its 16-character key.

Replay detects drift against the saved record. It cannot independently
recover the original model logits, guarantee honest judgments or exclude
training exposure. Timing is descriptive. The user-facing application
has a separate pipeline.

## Trace one decision

1. Choose a key in [queries.json](queries.json). The six top-five lists
   are in [final.json](../nq_search/final.json). Each passage ID resolves
   to [displayed text](../nq_search/final-evidence.json) and one or more
   locators. The first locator supplies the article title, old revision
   URL and candidate number used for location credit.
2. Look up `baseline/main/KEY` or `alternative/main/KEY` in
   [proposals.json](proposals.json). Find its request hash under a batch's
   `results` in [baseline.json](baseline.json) or
   [alternative.json](alternative.json). An identical prompt appears
   only once. Controls are under `baseline/empty/KEY`.
3. For a well-formed proposed answer, look up `judge` in
   [verify.json](verify.json). The verifier sees the question, proposed
   answer, title and cited paragraph. It cannot see the answer key, rank,
   retrieval condition, other candidates or blind ratings. The original
   proposal is either released unchanged or withheld.
4. Join the decision's `card` with [reading A](audit_a.tsv) and
   [reading B](audit_b.tsv). Matching S or N determines the support
   outcome. All other pairs are U. The independent [NQ key](key.json)
   scores normalized text and the displayed source position separately.
   A blocked row keeps the proposed text and its evidence grade for audit.
   Only a delivered response can earn credit or count as a delivery error.

`hit` counts an annotated top-five position. `accepted` means the cited
position matches. `exact` compares normalized text. `benefit` requires
both exact text and clear support. `joint` additionally requires the
annotated location. `harm` denotes an unsupported delivery, including
missing evidence for the relation. It does not establish real-world harm
or factual falsity. A page-specific null can still have a supported
answer elsewhere. It earns no exact-match credit.

## Reconstruct inputs and run fresh inference

Rebuild the raw data following [SOURCES.md](SOURCES.md), then the six
searches following [the retrieval instructions](../../nq_search/README.md).
To check every displayed paragraph against the full indexes, run

```bash
python3.11 -B -m nq_final.retrieval dev --corpus run/q4/corpus.json
python3.11 -B -m nq_final.retrieval final --corpus run/v2/corpus.json
```

For optional fresh generation, use the pinned MLX environment and public
four-bit weights from [study 4](../nq_quote/README.md). Place both
`g3-7b` and `reader3` under `models/`. The token check requires local
tokenizers and no inference. The last loop runs the models on Apple
silicon and saves its own checkpoints under the ignored directory.

```bash
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
set -e
for stage in baseline alternative verify
do
  python3.11 -B -m nq_final.run "$stage" prepare
  python3.11 -B -m nq_final.run "$stage" tokens --models models
done
for stage in baseline alternative verify
do
  python3.11 -Bu -m nq_final.run "$stage" infer --models models --out run/v2/repeat
done
```

The repeat uses the original frozen proposals as verifier inputs. Compare
by request hash and token IDs. Hardware, runtime and batch differences can
change generation. A changed answer needs a fresh verdict and new blind
readings. To repeat the full protocol with new outputs, use a separate
checkout and separate result paths. Preserve all original observations.

In the original run, each `prepare` preceded `infer`, then `archive`
validated the complete output before the next stage. Baseline inference
began with an independently computed BM25 ranking during index encoding.
Every position must match the final BM25 ranking. The treatment was
chosen on development data before comparing all six transfer rankings. After generation
`python3.11 -B -m nq_final.audit --batch 80` materializes the next packet
of distinct blinded cards in `run/v2/`. Cards can also be generated from
completed batches while inference continues. Packet order has no scoring
role. For each card, judge only the answer to the exact question in the
historical snapshot. S means direct or unambiguous evidence. N means
missing, contradictory or irrelevant evidence. U covers partial evidence,
ambiguous entities or unresolved time. An answer mention alone is
insufficient. Two separate readings supply TSV columns `id`, `label`,
`reason` in files with suffixes `_a.tsv` and `_b.tsv`. The original
`--merge` refuses to replace existing readings. All derived artifacts
use create-or-compare semantics.
