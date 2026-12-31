# Reproduce the paired NQ200 comparison

[Report](REPORT.md) · [Protocol](../../docs/plans/nq-200.md) · [Code](../../nq_200/)

Use Python 3.11 from the repository root. The analysis reuses the frozen
[original pilot](../nq_pilot/README.md) only for the exclusion list, shared
utilities and verifier prompt. Commit c1d2dea fixes the sample and generation
before inference. No private inputs, live service or API keys are required.

## Offline replay

```bash
python3.11 -B -m unittest -q tests.test_nq_200
python3.11 -B -m nq_200.score
python3.11 -B -m nq_200.format_check
python3.11 -B -m nq_200.diagnostics
```

The scorer checks the [input manifest](manifest.json), reconstructs both sets
of messages and verifies coverage and hashes. It recomputes the dispositions,
agreements and paired intervals and checks the serialized results. The two
evidence ledgers are frozen judgments. Replaying preserves those readings.
A hash detects drift against the committed version. It cannot authenticate a
prediction or establish factual truth.

## Rebuild the sample and rankings

Create a separate Python 3.11 environment with PyArrow 21.0.0. Download the
two public files only when absent. The builder verifies the file digests in
[index.json](index.json). Do not use the pilot shard. Source files and the
full corpus stay under the ignored run directory.

```bash
mkdir -p run/nq200
rev=e8103d566bef4154c2c12b17c6095ec5275840cc
base=https://huggingface.co/datasets/google-research-datasets/natural_questions/resolve
for i in 1 2
do
  file=run/nq200/dev0${i}.parquet
  test -f "$file" || curl -fLsS --retry 3 "$base/$rev/default/validation-0000${i}-of-00007.parquet" -o "$file"
done
python3.11 -B -m nq_200.build --write
python3.11 -B -m nq_200.retrieve
python3.11 -B -m nq_200.panels --write
```

Here `--write` creates missing artifacts and checks any existing files without
replacing them. The last command makes the shuffled review packet from stored
generation and the reconstructed corpus. The two evaluators must each receive
only that packet and the same support rubric. Never expose rank, outcome,
votes or the other ledger. A fresh reading is a separate experiment.

## Repeat inference with the original local weights

On Apple silicon use the [runtime pins](../../requirements-macos.txt) and a
dedicated model root containing the two [verified readers](../../models.py).
The runner uses only the existing local model cache, MLX seed 0, greedy
decoding, up to 4,096 prompt tokens and either 48 or five output tokens.
The generation and verification batches are independently resumable. Output
files contain elapsed milliseconds, so compare raw strings and message hashes
rather than wall times. Hardware and library changes can affect generation.

```bash
python3.11 -B -m nq_200.run generation --models models --dest run/repeat
python3.11 -B -m nq_200.run verification --models models --dest run/repeat
python3.11 -B - <<'PY'
from pathlib import Path
from nq_200 import load
for name in ("generation.json", "verification.json"):
    old = load(name)
    new = load(Path("run/repeat", name).resolve())
    assert old["config"] == new["config"]
    assert old["results"].keys() == new["results"].keys()
    print(name, sum(row["raw"] != new["results"][k]["raw"]
                    for k, row in old["results"].items()), "raw differences")
PY
```

Verification always uses the committed proposals to isolate verifier drift.
A changed proposal needs its own new controls, readings and analysis. For
the original run each new batch was copied from the ignored working directory
to the frozen results only after all observations passed validation.

## File guide

* [Queries](queries.json) join [ranked paragraph IDs](ranking.json) and
  [generation](generation.json) on the first 16 hex digits of the seeded case
  hash. [Exclusions](excluded.json) use full hashes to record each omitted row.
* [Passages](passages.json) and [neighboring paragraphs](neighbors.json) carry
  article titles, revision URLs, original NQ IDs, paragraph candidate indices,
  H2 section numbers and half-open token intervals including markup.
* [Reference key](key.json) stores original short answers, normalized votes
  with long-answer indices, strata and accepted locations. The scorer reads it
  only after proposal generation. [Verification](verification.json) uses case
  IDs with optional empty or adjacent suffixes.
* [First](audit_a.tsv) and [second](audit_b.tsv) blind readings use salted
  content IDs. [Paired outcomes](pairs.json) and [controls](controls.json)
  connect each ID to its two labels, consensus and verification decision.
  The two arms share a single proposal and a single retrieval list.
* [Metrics](metrics.json) include all strata, matched-coverage expectations,
  blind agreement, confusion counts and bootstrap intervals. Undefined rates
  are null. A missing category in an observed frequency table has count zero.

## Separate format diagnostic

Commit 3b417ca sealed the strict outcomes before the extra pass. The
[format review](format/review.json) contains the ordered classification of
31 malformed outputs. Only a single bracketed ID at the start, followed by
one nonempty line with no other brackets and no UNKNOWN, enters this pass.
The original 200 raw generations stay unchanged. This diagnostic does not
require the generated span to be short, complete or verbatim. It can admit
truncated prose. [Audit A](format/audit_a.tsv) and [audit B](format/audit_b.tsv)
were read independently of the [14 extra decisions](format/prefix.json).
[Diagnostics](diagnostics.json) also count the refusals with exact normalized
answer tokens in an accepted retrieved paragraph. [Adjudication](adjudication.tsv)
records the scope and wording issues separately from scoring.

Use `python3.11 -B -m nq_200.format_check --packet` for a new review packet.
For an optional fresh verifier run use `python3.11 -B -m nq_200.format_check --models models`
in a clean run directory. It writes under `run/nq200/`. The SVG in the report
is reproducible via `python3.11 -B -m nq_200.figure`.

## Attribution

NQ-derived materials and adapted annotations in this directory are available
under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Credit Google Research, Kwiatkowski et al. (2019),
[Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/),
and the Wikipedia contributors to each article identified by the revision
links in the passage, neighbor and reference files. Each article history lists
its contributors. See the [dataset card](https://huggingface.co/datasets/google-research-datasets/natural_questions)
and [pinned files](https://huggingface.co/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc).
Adaptations include selection, markup removal, token spacing, deduplication,
grouping, vote normalization, new evidence judgments and derived measurements.
The new judgments do not come from the original NQ annotators.
