# Series 2 · Experiment 5 · Reproduction

[Report](REPORT.md) · [Русский обзор](report.ru.html) · [Results tables](TABLES.md) · [Roadmap](../../docs/ROADMAP.md)
· [Precommitted protocol](../../docs/plans/nq-sentence.md) · [Code](../../nq_sentence/)

## Replay without any installed models

Run at the project root with Python 3.11. The standard library and this
checkout suffice. The results refer to archived revisions of Wikipedia.

```bash
python3.11 -B -m nq_quote.score
python3.11 -B -m nq_sentence.score
python3.11 -B -m nq_sentence.tables
python3.11 -B -m nq_sentence.summary
python3.11 -B -m unittest discover -s tests -p 'test_sentence*.py' -q
```

The first command checks the [preceding study](../nq_quote/README.md).
This study uses only its **base** proposals, including the original
abstentions and malformed replies. The previous manifest fingerprint is
pinned in [design.py](../../nq_sentence/design.py). New decisions are
checked against the unfiltered and full-paragraph outcomes from that
study, including the controls. Replaying these data does not establish
generalization to new questions or authenticate the collection of ratings.

## Trace one decision

1. Find a row in [decisions](decisions.json) using model, kind, question
   digest `k` and arm. The [questions](../nq_quote/queries.json),
   [references](../nq_quote/key.json) and [ranking](../nq_quote/ranking.json)
   are keyed by this digest. Reconstructing the fixed control panels uses
   annotation groups and accepted locations. Reference answer strings
   are used for scoring and never supplied as labels in model requests
   or evidence cards.
2. Resolve `pid` in [passages](../nq_quote/passages.json). The first
   locator identifies the displayed revision, candidate and token range.
   For one sentence or a window, `offsets` select the original body with
   Python's half-open Unicode slicing. No rejoining or cleanup is applied.
3. In [selections](selections.json) use the model and `kind/k` to find
   sentence boundaries, raw selector output and one-based choice. The
   selector UID points to [select3](select3.json) or [select7](select7.json).
   The selected number is a forced relevance choice even for bad answers.
4. For a filter, look up the judge UID in [judge3](judge3.json) or
   [judge7](judge7.json). A reused verdict instead comes from
   [verify3](../nq_quote/verify3.json) or [verify7](../nq_quote/verify7.json).
   The suffix identifies the **answer generator**. A 3B answer is checked
   by 7B, and a 7B answer by 3B. A repeated prompt on one verifier shares
   its archived output, including any identical excerpt from study 4.
5. The full card and evidence card refer to blind evidence grades, separate
   from the machine verdict. Look for their digests in [A](audit_a.tsv)
   and [B](audit_b.tsv) or the [prior A](../nq_quote/audit_a.tsv) and
   [prior B](../nq_quote/audit_b.tsv) for exact matches. Disagreement gives U.
   Both the paragraph and shown excerpt must support an answer to count
   toward the stricter `benefit_with_excerpt` measure.

[Manifest](manifest.json) · [Aggregate metrics and all paired estimates](metrics.json)

## Optional local inference

Use the pinned [Apple silicon environment](../../requirements-macos.txt)
and [previous model setup](../nq_quote/README.md#optional-model-replay-on-apple-silicon)
for the two Qwen2.5 Instruct 4-bit readers. The following commands assume
both model directories live under `models/`. Each run uses a stage-specific
sealed packet in the ignored `run/q5` directory. Do not share caches
between independently modified experiments.

```bash
set -e
for stage in select3 select7 judge3 judge7
do
  python3.11 -B -m nq_sentence.run "$stage" --prepare
  python3.11 -B -m nq_sentence.run "$stage" --models models --tokens
done
```

The second command checks all new rendered prompt hashes, token counts
and decoded outputs with the local tokenizers. No inference is required.
For a fresh inference replay of those four fixed packets, run the following commands.

```bash
set -e
for stage in select3 select7 judge3 judge7
do
  python3.11 -Bu -m nq_sentence.run "$stage" --infer --models models --out run/q5/repeat
done
```

The historical warmup comes from study 2 and contributes no observation.
The inference process reads a prepared packet and its lock. Model files
are checked locally. Resumption requires the same packet and runtime and
only accepts whole checkpoint lines. Generation can vary with hardware.
The judge packets above re-create the **original** choices. To evaluate
different selector outputs in a separate experiment, use a new checkout
and new result paths. Freeze each new stage with `--archive` before
preparing subsequent stages. Archived files will not be overwritten.

## Evidence review

`python3.11 -B -m nq_sentence.audit --view sentence --batch 80` builds
a packet of outstanding distinct cards under `run/q5`. Repeat, then use
`--view neighbors` until none remain. Only the question, proposed answer,
article title and exact evidence are shown. Each blind reading records
`id`, `label` and a short English `reason` as tab-separated values.
Use S for direct or unambiguous support for the requested relation, N
for missing or contradictory evidence, U for partial or ambiguous evidence.
Withhold other readings, references, model identities, rankings and machine
decisions. New readings must be stored separately from the archive.
`--merge` verifies both complete ledgers before creating new files.

## Attribution

The [previous source and license notes](../nq_quote/README.md#attribution)
apply to these adaptations. Credit Google Research, Kwiatkowski et al.
(2019), Natural Questions and Wikipedia contributors listed in the linked
revision histories. NQ-derived content is under
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Added transformations include sentence boundaries, selected ranges, new
evidence readings, verification results and comparisons.
