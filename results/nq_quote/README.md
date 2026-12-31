# Series 2 · Experiment 4 · Evidence and replay

[Report](REPORT.md) · [Locked design](../../docs/plans/nq-quote.md) ·
[Source](../../nq_quote/) · [Metrics](metrics.json) · [Tables](TABLES.md) ·
[Краткий отчёт на русском](report.ru.html)

The local input lock and generation code are in `4c12673`, based on the
[previous study](../nq_generation/REPORT.md) at `d4897fc`. This study
uses only public English Natural Questions and historical Wikipedia texts.
The live app and earlier observations are independent of this run.

## Recompute from the observations

Run at the repository root with Python 3.11. No network, installed model,
private corpus or credentials are needed for these commands.

```bash
python3.11 -B -m nq_quote.score
python3.11 -B -m nq_quote.tables
python3.11 -B -m nq_quote.summary
python3.11 -B -m unittest discover -s tests -p 'test_quote*.py' -q
```

The scorer verifies [canonical input hashes](manifest.json), reconstructs
the five-passage displays, parses all completions again, checks recorded
batch order, template hashes, source positions, judge routing and audit
coverage, then regenerates the [decisions](outcomes.json) and paired tables
in memory. Missing records and hash drift fail closed. A replay verifies
internal consistency with the frozen files. It cannot authenticate a judgment,
rule out pretraining exposure or establish that the reader used an excerpt.

## Public source reconstruction

The frozen [index](index.json) records the revision, shard SHA-256 digests,
complete corpus hashes and exclusions. Start with the full indexes from
[experiment 2](../nq_200/README.md#rebuild-the-sample-and-rankings) and
[experiment 3](../nq_generation/README.md#rebuild-retrieval). Use PyArrow
21.0.0. The following downloads are only for rebuilding the raw collection.

```bash
mkdir -p run/q4
rev=e8103d566bef4154c2c12b17c6095ec5275840cc
base=https://huggingface.co/datasets/google-research-datasets/natural_questions/resolve
for i in 5 6
do
  file=run/q4/dev0${i}.parquet
  test -f "$file" || curl -fLsS --retry 3 "$base/$rev/default/validation-0000${i}-of-00007.parquet" -o "$file"
done
python3.11 -B -m nq_quote.cohort --prior-corpus run/nq200/corpus.json \
  --generation-corpus run/g3/corpus.json --write
```

Only the first displayed locator for a duplicate body counts toward accepted
citation identity. The [passages](passages.json) retain the original NQ ID,
revision URL, paragraph index, section and half-open token coordinates. The
[queries](queries.json), [key](key.json) and [ranking](ranking.json) join on a
seeded question digest. Queries alone determine BM25 scores. The key is used
to select controls, never appended to an inference message.

## Optional model replay on Apple silicon

Install the [pinned runtime](../../requirements-macos.txt) in a dedicated
environment. To obtain missing public weights, run the first two commands
once without `--check-only`. No code or weights from a hosted model API
are used. For the two passes of each generator, `gen3` and `gen7` denote
the generator. The suffix of `verify3` or `verify7` also denotes whose
answers are checked, so the actual model for verification is the other size.

```bash
python3.11 -B models.py --models models --readers-only --check-only
python3.11 -B -m nq_generation.assets --models models --family g3-7b --check-only
for stage in gen3 gen7 verify3 verify7
do
  python3.11 -B -m nq_quote.protocol "$stage" --write || break
  python3.11 -B -m nq_quote.replay "$stage" --models models || break
done
```

The token check re-renders every prompt and decodes every saved token
sequence without loading weights. A fresh run with optional inference
should use its own ignored output directory. This can take more than an hour.

```bash
for stage in gen3 gen7 verify3 verify7
do
  python3.11 -Bu -m nq_quote.infer "$stage" --models models --out run/q4/repeat || break
done
```

The command above replays the same four fixed packets. The judge packets
reconstruct **the original** generation outputs. For a new end-to-end
study, use a separate checkout with new output paths, freeze newly generated
results before constructing the judge packets and collect new blind ratings.
Do not overwrite the archived observations. The inference runner consumes
the packet only. A checkpoint can resume whole batches on the same runtime.
Preserve a torn checkpoint and recover complete lines in a new directory.
`--smoke` uses historical warmup inputs. Fresh outputs can change with
hardware or batch composition. Timing alone is never an equality check.

## Reading the evidence

Each [3B](parsed-3b.json) or [7B](parsed-7b.json) decision maps to a request
in [gen3](gen3.json) or [gen7](gen7.json). Exact quotes point into the
displayed body with half-open Unicode character offsets, distinct from the
source token coordinates. The first exact occurrence is recorded. The
`judge` field points to [verify3](verify3.json) or [verify7](verify7.json)
when eligible. Shared inputs are scored once. The base proposal and the
request for a quote are generated separately. All filter decisions reuse
those outputs without changing a word.

[A](audit_a.tsv) and [B](audit_b.tsv) are independent evidence readings
with short reasons. Rebuild packets in a clean ignored directory using
`python3.11 -B -m nq_quote.audit --batch 90 --view paragraph` and then
`--view excerpt` until no new cards remain. Each reader sees only the
question, proposed answer, source title and evidence. A 16-character
content digest identifies each distinct tuple. The same text can appear
in both roles. Use S for a directly supported or clearly entailed answer,
N for absent or conflicting evidence, and U for partial or ambiguous
support. Disagreement gives U. Do not show model decisions, source rank,
gold answers or other readings. This is a fresh research rating, separate
from the original dataset annotations.

## Interpreting extra diagnostics

A refusal is a valid JSON object with every field null. `bare_nulls` counts
a specific format error, two or three standalone null tokens. On empty
panels, inspect all other non-refusals in the archived completions. IDs
are impossible on an empty display. Zero deliveries here is a parser
property. The raw attempts are the behavioral control.

For rejected excerpts, `whitespace_only` collapses whitespace runs. The
additional `spacing_span` check compares sequences of case-sensitive words
and individual punctuation marks, allowing spaces before punctuation to
change. It requires exactly one match within the cited body. `normalized`
uses the more permissive answer normalization. `other` records exact matches
elsewhere in the five passages. These checks can overlap. They never
promote a claim or feed the semantic verifier. The spacing, different-source,
retrieval subgroup and paired format breakdowns are descriptive diagnostics
added after inspecting completions.

## Attribution

NQ-derived content and adaptations here use
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Credit Google Research, Kwiatkowski et al. (2019),
[Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/),
and the Wikipedia contributors identified via the revision URLs in the
passages and answer key. Article histories list the contributors. See the
[dataset card](https://huggingface.co/datasets/google-research-datasets/natural_questions)
and [pinned files](https://huggingface.co/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc).
Adaptations include selection, token spacing, markup removal, deduplication,
normalized votes, answer and quote proposals, new evidence judgments and
measurements.
