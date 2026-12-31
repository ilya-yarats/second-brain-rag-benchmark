# Study 7 · Rebuilding the question set and Wikipedia index

[Design](../../docs/plans/nq-final.md) · [Builder](../../nq_final/cohort.py) ·
[Input hashes](index.json) · [Questions](queries.json) ·
[References](key.json) · [Exclusions](excluded.json)

## Origin and reuse

Google Research, Kwiatkowski et al. (2019),
[Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/),
provides real English search queries paired with historical Wikipedia pages.
The [dataset card at the pinned revision](https://huggingface.co/datasets/google-research-datasets/natural_questions/blob/e8103d566bef4154c2c12b17c6095ec5275840cc/README.md)
identifies the data license. The NQ material and adaptations here use
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Credit also belongs to Wikipedia contributors. Each source locator and
reference preserves its revision URL. For any ID in `index.json` under
`article_oldids`, open `https://en.wikipedia.org/w/index.php?oldid=ID` and
follow the page history for contributors. Adaptations include sampling,
HTML removal, spacing NQ tokens, grouping identical paragraphs and the
addition of normalized labels and source coordinates.

The [NQ annotation format](https://github.com/google-research-datasets/natural-questions#annotations)
provides one annotation per training example. These questions were held
out from earlier studies in this project. The public training split may
have contributed to model training. This is a local experiment with a
restricted search collection. It cannot estimate performance on Google's
hidden test set, all Wikipedia pages, current facts or private collections.

## Frozen sample

The first four training shards contained 4,284 rows. The source checks
and annotation rules left 746 single-answer rows and 1,850 null rows
before enforcing quotas and within-sample uniqueness. The final 500
questions cover 500 distinct pages. The complete collection contains
46,708 different paragraph texts and 46,725 locators on 1,868 pages.
All 400 answer rows retain their annotated paragraph as a displayed
source. This guarantees availability in the index, without guaranteeing
that any search method returns it.

The exclusion scan covered 620 earlier questions, 5,980 earlier page
titles and revision IDs and 144,715 normalized paragraph texts. Of the
3,784 unselected rows, 688 matched earlier sources and six would have
repeated an already selected page. Thirteen rows had an empty normalized
answer or a mismatch between annotated text and the plain-text token
span. See [the index](index.json) for every count and [the ledger](excluded.json)
for the reason assigned to each individual question digest.

## Rebuild locally

Use Python 3.11 and PyArrow 21.0.0 at the repository root. To reconstruct
the complete earlier indexes, follow the source steps for studies
[2](../nq_200/README.md#rebuild-the-sample-and-rankings),
[3](../nq_generation/README.md#reproduce-the-comparison) and
[4](../nq_quote/README.md#public-source-reconstruction) in that order.
The pilot uses its checked-in inputs and references. Studies 5 and 6
reused study 4. No reader weights, hosted inference or credentials are
required for the cohort builder.

The [file listing](https://huggingface.co/api/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc/default?limit=4)
provides the byte lengths and LFS SHA-256 values in `index.json`. The
builder checks all four files before parsing. The only network operations
below are public file downloads into the ignored working directory.

```bash
mkdir -p run/v2
rev=e8103d566bef4154c2c12b17c6095ec5275840cc
base=https://huggingface.co/datasets/google-research-datasets/natural_questions/resolve
for i in 0 1 2 3
do
  file=run/v2/train0${i}.parquet
  test -f "$file" || curl -fLsS --retry 3 "$base/$rev/default/train-0000${i}-of-00287.parquet" -o "$file"
done
python3.11 -B -m nq_final.cohort --prior-corpus run/nq200/corpus.json \
  --generation-corpus run/g3/corpus.json --quote-corpus run/q4/corpus.json --write
python3.11 -B -m unittest discover -s tests -p 'test_final_cohort.py' -v
```

`--write` creates missing artifacts only, including `run/v2/corpus.json`.
Omit it for a read-only reconstruction and byte comparison. JSON fingerprints
are SHA-256 over UTF-8 with sorted keys, two-space indentation, unescaped
Unicode and a trailing newline. The offline tests can also run independently
without PyArrow, raw files or full indexes. They check the archived sample
and visible source records. Rebuilding is required to check all passages
and every non-displayed source in the previous collections.

## Selection and leakage checks

1. Verify the pilot, earlier query and reference files, and the three
   full historical indexes against their canonical hashes. Exclude previous
   NQ IDs, normalized page titles and Wikipedia revision IDs. Require a
   resolved English Wikipedia revision URL and a nonempty question. Remove
   prior normalized question matches and filter previous paragraph bodies
   before testing annotation eligibility. Text for overlap checks uses
   Unicode NFC, case folding and space-joined word tokens.
2. Keep top-level NQ paragraph candidates with 16–180 non-HTML tokens.
   Preserve candidate number, section and half-open source token interval.
   A short answer must have a single span inside the annotated, indexed
   paragraph. Check the long-answer coordinates and the normalized text at
   the short span. A null has no long or short answer on the annotated
   page. Another page may contain an answer. Yes/no, multiple spans and
   long-only annotations do not qualify. A single annotation gives no
   estimate of inter-annotator agreement.
3. Order by SHA-256 of `nq-final-v1|<NQ id>`, taking 400 answer rows
   followed by 100 null rows. Allow one query per normalized title and
   revision. Disallow token-set Jaccard similarity ≥0.85 to any previous
   or already accepted question. The first 16 hex digits join questions
   with references. The exclusion ledger uses full digests and one reason
   per unselected row. Once a group fills, its remaining eligible rows
   are marked `quota`. No retrieval result or generated answer enters
   sampling. These checks cannot exclude paraphrases or related facts.
4. Keep those 500 article revisions and fill the remaining 1,368 slots in
   SHA-256 order of `nq-final-corpus-v1|<NQ id>` from source-eligible rows.
   An unselected question can supply an article. Retain distinct normalized
   titles and revisions. This matches the study 4 page count and ensures
   the annotated source is available for every answer question. Paragraph
   counts and difficulty may differ. Merge byte-identical bodies in that
   same independent order, retaining all locators. Only the first locator
   is displayed. Reconstruction fails if any accepted paragraph loses
   its visible source identity.
