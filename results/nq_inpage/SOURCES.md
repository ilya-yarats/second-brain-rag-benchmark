# Series 3.1 · Where the 200 new questions came from

[Study plan](../../docs/plans/nq-inpage.md) · [Builder](../../nq_inpage/cohort.py) ·
[Questions](queries.json) · [References](key.json) · [Counts and hashes](index.json) ·
[Excluded rows](excluded.json)

## Source and reuse

The questions, annotations and archived English Wikipedia pages come from
Google Research, Kwiatkowski et al. (2019),
[Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/).
We use the same [pinned public dataset](https://huggingface.co/datasets/google-research-datasets/natural_questions/blob/e8103d566bef4154c2c12b17c6095ec5275840cc/README.md)
as [study 7](../nq_final/SOURCES.md). NQ material and the adapted data here
use [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Credit also goes to Wikipedia contributors. Each reference includes its
revision URL. Follow the page history there for contributors. Adaptations
include sampling, stripping HTML, joining NQ tokens with spaces, grouping
identical paragraphs, normalizing answer labels and adding source coordinates.

These are previously untested questions within this project. The four
training shards were processed for v2 and are publicly available. Prior
model exposure is unknown. The sample cannot estimate performance on the
hidden NQ test set, other languages, all of Wikipedia or private archives.
A single NQ annotation describes one historical article. A null means the
annotator supplied neither a long nor a short answer on that page. Other
articles may answer the question.

## Selection before retrieval

The builder verifies the pilot, historical query and reference files, all
four complete previous indexes and the [v2 exclusion ledger](../nq_final/excluded.json).
It checks all stored locators, including those behind a displayed copy.
Only rows with the v2 reason `quota` can enter this sample. An untested
question could already have contributed its article to the v2 index.

| Step | Rows left |
| --- | ---: |
| Four NQ training shards | 4,284 |
| Listed as `quota` in v2 | 2,090 |
| Remove 1,008 previously indexed IDs, titles or revisions | 1,082 |
| Remove one page left empty after paragraph filtering | 1,081 |
| Eligible before caps, 174 answer and 907 null | 1,081 |
| Selected, 160 answer and 40 null | 200 |

The history covers 1,120 questions, 7,848 NQ IDs, 7,848 normalized titles,
7,848 Wikipedia revision IDs and 191,421 normalized paragraph bodies.
All five overlap counts are zero for the selected additions. The same
frozen v2 pages still serve as distractors in the combined search index.

- Resolve English Wikipedia revision URLs and reject previous IDs, titles,
  revisions and normalized questions. For comparison, apply Unicode NFC
  and case folding, then join word tokens with spaces. Remove prior
  normalized bodies before testing eligibility.
- Keep top-level paragraph candidates with 16–180 non-HTML tokens. Save
  candidate number, section and half-open token interval. Apply the
  [v2 annotation checks](../../nq_final/cohort.py) again. An answer must
  have a single span inside its indexed paragraph, matching both the
  annotated boundaries and the normalized text at that span. Exclude
  long-only, yes/no and multi-span answers.
- Visit answer rows first, then nulls, each in ascending SHA-256 order of
  `nq-inpage-v1|<NQ id>`. Accept at most one query per normalized title and
  revision. Reject token-set Jaccard similarity ≥0.85 to any historical or
  already selected question. Cap each group separately at 160 and 40,
  taking all available if fewer qualify. No retrieval result or model
  output enters selection. Related facts and paraphrases can still recur.
- Join questions to references by the first 16 hexadecimal digits of the
  selection hash. The exclusion ledger gives one reason per unselected row,
  keyed by its full hash. The remaining 881 rows after the caps are marked
  `quota` without further within-sample duplicate checks.
- Add exactly the 200 selected revisions in SHA-256 order of
  `nq-inpage-pages-v1|<NQ id>`. Merge byte-identical paragraph bodies and
  preserve all locators. Only the first is displayed. Rebuilding fails if
  any selected page or annotated candidate loses its visible identity.
  These additions have 4,905 distinct bodies and 4,907 locators. The
  `corpus_sha256`, `paragraphs` and `locators` fields in this index refer
  only to the additions. Together with the 46,708 v2 bodies the search
  collection contains 51,613 paragraphs.

## Local reproduction

Run from the repository root with Python 3.11 and PyArrow 21.0.0. The
[study 7 source instructions](../nq_final/SOURCES.md#rebuild-locally)
describe obtaining the public files and rebuilding the four prior indexes.
The full indexes and raw training shards are large and excluded from Git.
The command below reads local files only. It requires no service,
credentials, model weights or inference. Supply other paths if the files
are in separate working directories.

```bash
python3.11 -B -m nq_inpage.cohort \
  --prior-corpus run/nq200/corpus.json \
  --generation-corpus run/g3/corpus.json \
  --quote-corpus run/q4/corpus.json \
  --final-corpus run/v2/corpus.json \
  --shards run/v2 --write
python3.11 -B -m unittest tests.test_inpage_cohort -v
```

The builder checks the lengths and SHA-256 digests of `train00.parquet`
through `train03.parquet` before scanning. With `--write` it creates missing
files only, including the local `run/inpage/new.json`. Omit that flag for
a read-only rebuild and comparison. JSON fingerprints use SHA-256 over
UTF-8 with sorted keys, two-space indentation, unescaped Unicode and a
final newline. The unit tests run independently of PyArrow and the large
files. A complete rebuild is required to check every historical body,
hidden locator and original annotation.
