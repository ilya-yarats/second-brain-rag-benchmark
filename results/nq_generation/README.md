# Series 2 · Experiment 3 · Generation and abstention

[Prespecified experiment](../../docs/plans/nq-generation.md) · [Previous study](../nq_200/REPORT.md)

## Execution choices frozen before fresh inference

Run all four pinned 4-bit readers. No verifier, reranking, retries, answer repair
or selected "best prompt". Main scores use the strict parser. Qwen's grammar
is a separate condition, with the same JSON prompt and fixed key order during
decoding. Allow two nulls or a nonblank string and a single ID. An absent
ID is still broken. A 48-token stop is reported independently of validity.

Use a single host for all main cells, in six-request microbatches sorted
by grammar, prompt length and request hash. Preserve batches on resume.
Device timings use the separate single-request path, with 12 historical
prompts and two warmups. Record completion latency from batch start and
attribute equal shares of each batch's wall time to its members for cost.
Do not compare these numbers directly to the old sequential study.

Use the two independent readings of the top-ranked accepted passage for
each historical hit and apply the same test to fresh hits. Judge a unique
(question, proposed answer, displayed title, paragraph) once per ledger.
Hide stage, scores and reference status. S requires the specific relation,
entity, scope and time to follow from the passage at the snapshot. N covers
a mismatch or insufficient evidence. U covers material ambiguity or partial
support and all disagreements. Keep all three outcomes visible. The primary
measure requires S and normalized exact agreement on a reference case.
Count unsupported delivery as N and also show the N + U sensitivity.
Any output other than a valid refusal on an empty panel is flagged for
inspection, including broken IDs and malformed responses.

The text prefix analysis accepts one initial or final ID only. For an
exploratory count of format loss, also inspect a leading complete JSON object
followed by prose, unambiguous integer answers with valid source IDs and
leading cited lines with extra prose. Require independent support and exact
agreement before describing a rescued exact answer. Never add these
cases to strict totals. Track aliases and equivalent dates separately.
Resample paired questions in the three original strata. The decision limits
are those in the plan. Do not retune on this sample.

## Attribution

The [same data attribution and share-alike terms](../nq_200/README.md#attribution)
apply to the NQ-derived material and adapted annotations here. Credit Google
Research, Kwiatkowski et al. (2019), [Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/),
and the Wikipedia contributors identified by each article revision in
[passages](passages.json) and the [key](key.json). Each history lists its
contributors. [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Adaptations include filtering, markup removal, token spacing, deduplication,
normalizing votes, new evidence judgments and measurements. The additional
readings are separate from the original NQ annotations.

## Reproduce the comparison

Use Python 3.11 at the repository root. [Report](REPORT.md) ·
[Metrics](metrics.json) · [Manifest](manifest.json) · [Code](../../nq_generation/).
The assignment and source texts were frozen locally in 88a3055. Before
collecting observations, 61027ac kept the original line wrapping across
policy changes and 504417a made checkpoint reads reject torn lines.

### Offline replay

```bash
python3.11 -B -m nq_generation.compare
python3.11 -B -m nq_generation.score
python3.11 -B -m unittest discover -s tests -p 'test_generation*.py' -q
```

This path requires neither weights nor a network. It checks the previous
archive and the new frozen inputs, reconstructs the message hashes, matches
each observation to its original microbatch and verifies its coverage.
It replays strict and auxiliary parsing and applies the stored readings.
A manifest detects drift against the frozen version. It cannot certify
that a judgment is correct. To verify all rendered templates and decode
all saved output IDs independently, also run the token checks below.

### Rebuild retrieval

Rebuild the [previous search collection](../nq_200/README.md#rebuild-the-sample-and-rankings)
first. The complete collection is needed to exclude earlier source pages,
even those that never appeared among the previous top five. With PyArrow
21.0.0 installed, add the two new validation shards. The builder checks
their SHA-256 digests before reading the records.

```bash
mkdir -p run/g3
rev=e8103d566bef4154c2c12b17c6095ec5275840cc
base=https://huggingface.co/datasets/google-research-datasets/natural_questions/resolve
for i in 3 4
do
  file=run/g3/dev0${i}.parquet
  test -f "$file" || curl -fLsS --retry 3 "$base/$rev/default/validation-0000${i}-of-00007.parquet" -o "$file"
done
python3.11 -B -m nq_generation.cohort --prior-corpus run/nq200/corpus.json --write
```

### Regenerate the development and inference packets

```bash
mkdir -p run/g3
python3.11 -B -m nq_generation.design --write
```

The design command also works directly from the committed evidence.
Existing files are compared with their reconstructed contents. The inference
packet for each stage contains only public messages and a grammar switch,
indexed by a content digest. The displayed ID to paragraph map is regenerated
separately when scoring. The builder needs annotations to prepare the
historical interventions and reference-removal controls. The five main
passages depend only on the query and frozen index.

### Optional local model checks and inference

Use the pinned [Apple silicon runtime](../../requirements-macos.txt). The
first two commands fetch missing public files. Supply `--check-only` on both
to require pre-existing files. The token check loads only the local tokenizer.

```bash
python3.11 -B models.py --models models --readers-only
python3.11 -B -m nq_generation.assets --models models
HF_HUB_OFFLINE=1 NQ_MODELS=models python3.11 -B -m unittest -q tests.test_generation_schema
for stage in diagnostic reader reader3 g3-smol g3-7b
do
  python3.11 -B -m nq_generation.tokens "$stage" --models models
done
```

Time the development prompts on both devices before selecting a single
host. The device output path must be new on each device. The full inference
loop below is separate and optional. It can take over an hour.

```bash
python3.11 -B -m nq_generation.device --models models --input run/g3/device-input.json --out run/g3/device.json
for stage in diagnostic reader reader3 g3-smol g3-7b
do
  python3.11 -Bu -m nq_generation.infer "$stage" --models models --out run/g3/repeat || break
done
```

Each stage verifies weight files, warms up, checks the request digest and
saves one line per completed batch. Use the same command and directory to
resume a cleanly interrupted stage. Preserve a torn file and recover only
whole lines in a separate directory. Compare generated token sequences, not
wall times. Keep the frozen results intact. A different batch composition,
runtime or chip can change the selected token even with sampling disabled.
The two extra readers use their native chat templates. SmolLM3 uses the
non-thinking mode and the fixed development template date to avoid drift.

### Evidence trail

[Questions](queries.json), [rankings](ranking.json) and [reference answers](key.json)
join on the case key. Each [paragraph](passages.json) retains the article URL,
original annotation candidate, section and half-open token offsets. Only its
displayed locator can earn accepted-source credit. [Index](index.json) and
[exclusions](excluded.json) record reproducible split and coverage checks.
The raw files are [historical interventions](diagnostic.json), [Qwen 1.5B](reader.json),
[Qwen 3B](reader3.json), [SmolLM3](g3-smol.json) and [Qwen 7B](g3-7b.json).
[Decisions](decisions.json) maps stage, panel, cell and question to request
ID, strict status, any auxiliary candidate, and evidence card ID. An auxiliary
candidate never counts as a delivered answer.

The historical hit cards and the remaining unique cards have separate pairs
of ledgers ([old A](ref_a.tsv), [old B](ref_b.tsv), [A](audit_a.tsv),
[B](audit_b.tsv)). A card ID is the first 12 hex characters of the canonical
JSON digest of its four fields. Repeated cards share readings across arms.
To generate fresh packets for inspection use
`python3.11 -B -m nq_generation.audit --packet 100` in a clean run directory
until there are no pending cards. The original historical cards are generated
by the design command. Two independent readers see only the four fields and
card ID, with the common support rubric. Freeze each reading with a short
reason. Replaying the saved ratings does not solicit new judgments.

### Separate descriptive analyses

After seeing Markdown code blocks in the smaller Qwen's raw strings,
I added an exploratory count of complete, singly fenced JSON objects.
It strips only one matching fence around an otherwise valid object. This
changes no strict status or decision threshold. Candidates from first lines
can coexist with a refusal or a different citation later in the text.
Treat them as inspection candidates only. [Metrics](metrics.json) reports
mixed first lines separately. The prespecified prefix analysis accepts a
single citation and a single line only.

A separate descriptive pass classifies outputs without any passages as
a substantive answer attempt, decline or unclear. It also checks supported
non-exact answers for equivalent dates and aliases. These judgments are
kept apart from the two source-support ledgers. [Empty controls](empty.tsv)
and [variants](variants.tsv) join by content digest to the
[interpretation map](interpretation.json). The `--packet` option generates
the corresponding cards. Neither pass changes the main or auxiliary scores.

```bash
python3.11 -B -m nq_generation.interpret
python3.11 -B -m nq_generation.tables
```

The underlying observations were saved locally in 1fd5ebc. Reconstruct
the [tables](TABLES.md) and [figure](answers.svg) with the last command
plus `--write` in a disposable checkout. Leave previous results intact.
