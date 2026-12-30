# Reproduce the Natural Questions pilot

[Report](REPORT.md) · [Protocol](../../docs/plans/nq-evidence.md) · [Code](../../nq_pilot/)

Run commands from the repository root with Python 3.11. The first two use only
the standard library. They check the local run without regenerating any answers.

```bash
python3.11 -B -m unittest -q tests.test_nq_pilot
python3.11 -B -m nq_pilot.score
```

The scorer reconstructs the messages, verifies their hashes and checks the
canonical digest of the complete frozen reference key, including token ranges
and revision URLs. It validates panel and label coverage, replays both rankings
in both input orders, then
compares the serialized pairs and metrics with the recorded files. Message hashes
bind each observation to an input. They cannot authenticate the model output.
Use `--out run/nq/replay` on the scoring command for separate output files.

## Rebuild the panel

Install PyArrow 21.0.0 in an isolated Python 3.11 environment. If the shard is
already available, skip the download. The rebuild verifies SHA-256
`6566a5b9ac5dbe569f77cd7e565908a4194b538353d5dcd6243d7ea15e8e29fa`
before reading rows. The full 193,231,423-byte shard stays outside version control.

```bash
mkdir -p run/nq
curl -fLsS --retry 2 'https://huggingface.co/datasets/google-research-datasets/natural_questions/resolve/e8103d566bef4154c2c12b17c6095ec5275840cc/default/validation-00000-of-00007.parquet' -o run/nq/dev00.parquet
python3.11 -B -m nq_pilot.build run/nq/dev00.parquet
```

The command compares both [inputs](inputs.json) and [source keys](references.json)
byte for byte. Use `--out run/nq/rebuilt` to extract separate copies.
The first annotation slot must give one short span of at most eight words
inside a top-level paragraph. Keep paragraphs of 16–110 non-markup tokens.
Find H2 boundaries excluding Contents. Treat the lead as section zero.
Prefer contiguous normalized answer tokens, then nearest starting token offset,
then candidate index when choosing the immediate neighbor and remaining alternative.
Normalization uses NFC, case folding and runs of word characters. Reject duplicate
paragraphs, answers in queries and full question echoes. Take distinct titles and
questions in file order with quotas of 10 repeated-answer panels, five remaining
with 0–2 votes for the original and five remaining with 3–4. The two latter
strata are disjoint from the repeated-answer group.

Join files by case and passage IDs. The latter are opaque hashes, sorted to
hide the construction order. BM25 uses them for ties. A locator's `tokens` field
is a half-open interval in the original NQ document, including markup.
`votes` lists the original candidate first and then the four comparison votes.
Candidate 0 is valid. The value -1 records no selection. Each article URL links
to its exact revision. Passage hashes cover the non-markup tokens joined with
single spaces. The support ledger is a frozen interpretive input. It is not
derived from votes or reader predictions.

## Optional offline verification run

The run used Python 3.11 on Apple silicon with the repository
[runtime pins](../../requirements-macos.txt) and existing local `reader3` assets.
Use a model root containing `reader3/` with the exact
[file hashes](../../models.py) for revision
`4f83f8f146fdf28b512a06562b671d7af4fab457`. No model is bundled.
The runner verifies files offline, seeds MLX with 0, uses greedy decoding
and allows five tokens. It refuses to replace an existing output file.

```bash
python3.11 -B -m nq_pilot.verify --models models --out run/nq/fresh.json
cmp results/nq_pilot/reader.json run/nq/fresh.json
```

There are 60 passage calls and 20 empty-context controls. Output equality
can depend on hardware and library versions. The saved observations are the
canonical input to the offline scoring replay.

## Data attribution and terms

The NQ-derived data and adapted annotations here are provided under
[Creative Commons Attribution-ShareAlike 3.0 Unported](https://creativecommons.org/licenses/by-sa/3.0/).
Credit Google Research, Kwiatkowski et al. (2019),
[Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/),
and Wikipedia contributors for each article listed by title in [inputs.json](inputs.json)
and by revision link in [references.json](references.json). Article histories
identify individual contributors. See the [original dataset](https://ai.google.com/research/NaturalQuestions/download),
[pinned dataset card](https://huggingface.co/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc)
and [annotation description](https://github.com/google-research-datasets/natural-questions).
Changes include sampling, removing markup, token spacing, grouping paragraphs,
normalizing source URLs, replacing local identifiers, adding evidence judgments
and computing diagnostics. The original authors did not supply these new labels.
