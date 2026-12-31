# Series 3.2 · New questions on previously indexed articles

[Design](../../docs/plans/nq-rerank.md) · [Builder](../../nq_rerank/cohort.py) ·
[Queries](queries.json) · [Reference key](key.json) · [Selection counts and hashes](index.json) ·
[Exclusions](excluded.json)

## Origin and scope

The reserve panel uses 196 previously untested questions from the English
[Natural Questions dataset](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/)
(Kwiatkowski et al., 2019, Google Research) and historical pages by Wikipedia
contributors. The [pinned training split](https://huggingface.co/datasets/google-research-datasets/natural_questions/blob/e8103d566bef4154c2c12b17c6095ec5275840cc/README.md)
and adapted NQ material here use [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Follow each revision URL in the key to the article history for contributor
credits. Adaptations include sampling, removing HTML, joining tokens with
spaces, merging identical paragraph bodies, normalizing short answers and
retaining source coordinates.

The questions are new to this benchmark. Their articles already belonged
to the [v2 corpus](../nq_final/SOURCES.md) as potential distractors and
could have appeared as negative examples. This checks transfer to other
queries over the same 46,708 passages. Generalization to unseen documents,
the hidden NQ test set or a private collection remains open. Prior exposure
of pretrained models is unknown.

## Selection before ranking

| Selection step | Remaining rows |
| --- | ---: |
| Four NQ train shards, 00–03 | 4,284 |
| Unused rows marked `quota` in the [v2 ledger](../nq_final/excluded.json) | 2,090 |
| Source ID appears as a first locator in the v2 corpus | 935 |
| Valid candidates after checking previous source pages and visible paragraphs | 156 with a reference, 779 null |
| Selected by fixed hash order | 156 with a reference, 40 null |

The original caps were 200 with an answer and 40 null. All 156 eligible
answer questions were used. The other group retained its own cap. A null
means the annotator supplied neither a short nor a long answer on that
page. Another page could answer the question.

1. Check shard lengths and SHA-256 hashes, corpus identity, historical
   question lists, keys and v2 exclusions. Keep only first locators of
   merged paragraphs. Match NQ ID, title, URL, candidate, token interval,
   section and body to each original NQ page. Apply the
   [v2 span checks](../../nq_final/cohort.py) to visible candidates only.
   Each answer has one annotated short span in one indexed paragraph.
2. Exclude earlier target IDs, normalized titles and revision IDs, including
   null pages. History covers the pilot, studies 2.2, 2.3, 2.4, 2.7 and
   [3.1](../nq_inpage/SOURCES.md), totaling 1,320 distinct questions.
3. Visit answers first, then nulls, each by ascending SHA-256 of
   `nq-rerank-v1|<NQ id>`. Use one question per title and revision.
   Reject token-set Jaccard similarity ≥0.85 to any earlier or newly
   selected question after NFC normalization, case folding and word
   tokenization. Related facts and paraphrases can still recur.
   After a cap is reached, record the remaining rows as `quota`.
4. Join questions and references by the first 16 hexadecimal digits of
   the selection hash. Each excluded row has a reason under its full hash.
   Selection uses no retrieval results or generated answers.

## Rebuild locally

Start from the repository root with Python 3.11 and PyArrow 21.0.0.
Use the [v2 source instructions](../nq_final/SOURCES.md#rebuild-locally)
to reconstruct `run/v2/corpus.json` and the four pinned files
`train00.parquet` through `train03.parquet` in the same directory.
Pass another directory to `--v2` if needed. The commands work offline.

```bash
python3.11 -B -m nq_rerank.cohort --v2 run/v2
python3.11 -BS -m unittest tests.test_rerank_cohort -v
```

The first command rebuilds all four JSON files in memory and compares them
byte for byte. Adding `--write` creates missing outputs only. The tests
use the standard library and tracked files. They also check the historical
catalog, query disjointness and rejection of changed source coordinates.
