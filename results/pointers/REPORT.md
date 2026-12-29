# What survives when citation numbers change?

[Protocol and findings](../../EXPERIMENT-4.md) · [Offline comparison](review.html) · [Metrics and case IDs](metrics.json) · [Resolved quotes](evidence.json) · [1.5B traces](1.5B.json) · [3B traces](3B.json)

Each run has 72 questions. The five notes and their order stay fixed within each method. The two search methods use the same questions. Treat each row as a separate comparison.

## Primary comparison on 12 two-source questions

A joint pass requires a normalized answer match and exactly the required note set. Sentence IDs are resolved to their parent notes for the comparison. The stricter last column requires the right answer and exactly the reference sentences. All 12 questions count, including the one where retrieval missed a note.

| Search | Size | Direct joint | IDs text | IDs both cited | IDs joint | Gains | Losses | Change in pp (95% interval) | Exact sentences + text |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | 0 | 4 | 0 | 0 | 0 | 0 | +0.0 (+0.0 to +0.0) | 0 |
| Hybrid | 1.5B | 0 | 5 | 0 | 0 | 0 | 0 | +0.0 (+0.0 to +0.0) | 0 |
| BM25 | 3B | 5 | 8 | 0 | 0 | 0 | 5 | -41.7 (-66.7 to -16.7) | 0 |
| Hybrid | 3B | 1 | 8 | 0 | 0 | 0 | 1 | -8.3 (-25.0 to +0.0) | 0 |

The difference is Sentence IDs minus Direct. Intervals use 5,000 paired project resamples with seed 71. With 12 projects, a zero-width interval can simply mean no observed changes.

## All questions

All cited allows extras. Exact notes rejects extra or invalid numbers. The two joint slices partition 60 answerable questions. Missing citations count answers with no bracketed rank among those 60. Abstention requires UNKNOWN without citations.

| Search | Size | Prompt | Text /60 | All cited /60 | Exact notes /60 | Joint /60 | Joint /48 single | Joint /12 two notes | Abstain /12 | No citation /60 | Invalid ID /72 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Direct | 26 | 22 | 22 | 14 | 14 | 0 | 7 | 24 | 0 |
| BM25 | 1.5B | Sentence IDs | 17 | 15 | 15 | 10 | 10 | 0 | 6 | 39 | 0 |
| BM25 | 1.5B | Relabeled IDs | 15 | 12 | 12 | 3 | 3 | 0 | 6 | 40 | 0 |
| BM25 | 1.5B | Swapped examples | 26 | 11 | 11 | 6 | 6 | 0 | 7 | 40 | 0 |
| Hybrid | 1.5B | Direct | 26 | 22 | 22 | 16 | 16 | 0 | 8 | 28 | 0 |
| Hybrid | 1.5B | Sentence IDs | 18 | 17 | 17 | 10 | 10 | 0 | 7 | 35 | 0 |
| Hybrid | 1.5B | Relabeled IDs | 19 | 20 | 20 | 8 | 8 | 0 | 8 | 35 | 0 |
| Hybrid | 1.5B | Swapped examples | 26 | 16 | 16 | 10 | 10 | 0 | 8 | 37 | 0 |
| BM25 | 3B | Direct | 32 | 25 | 15 | 13 | 8 | 5 | 10 | 27 | 0 |
| BM25 | 3B | Sentence IDs | 27 | 39 | 39 | 17 | 17 | 0 | 7 | 9 | 0 |
| BM25 | 3B | Relabeled IDs | 27 | 29 | 29 | 11 | 11 | 0 | 7 | 10 | 0 |
| BM25 | 3B | Swapped examples | 28 | 25 | 15 | 9 | 6 | 3 | 11 | 21 | 0 |
| Hybrid | 3B | Direct | 29 | 24 | 13 | 10 | 9 | 1 | 9 | 24 | 0 |
| Hybrid | 3B | Sentence IDs | 28 | 43 | 43 | 18 | 18 | 0 | 9 | 1 | 0 |
| Hybrid | 3B | Relabeled IDs | 28 | 36 | 36 | 16 | 16 | 0 | 9 | 6 | 0 |
| Hybrid | 3B | Swapped examples | 29 | 28 | 17 | 11 | 10 | 1 | 9 | 20 | 0 |

## Does a correct note point to the right sentence?

The lookup copies literal body text from the five visible notes. Complete coverage permits extra sentences. Exact sentences requires equality with the reference set and valid IDs. A correct parent note can still contain a different fact. The reference set is one annotation.

| Search | Size | Prompt | Coverage /60 | Exact sentences /60 | Note joint /60 | Sentence joint /60 | Coverage /12 two notes | Sentence joint /12 two notes |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Sentence IDs | 9 | 9 | 10 | 5 | 0 | 0 |
| BM25 | 1.5B | Relabeled IDs | 9 | 9 | 3 | 2 | 0 | 0 |
| Hybrid | 1.5B | Sentence IDs | 9 | 9 | 10 | 4 | 0 | 0 |
| Hybrid | 1.5B | Relabeled IDs | 13 | 13 | 8 | 4 | 0 | 0 |
| BM25 | 3B | Sentence IDs | 30 | 30 | 17 | 15 | 0 | 0 |
| BM25 | 3B | Relabeled IDs | 18 | 18 | 11 | 7 | 0 | 0 |
| Hybrid | 3B | Sentence IDs | 29 | 29 | 18 | 14 | 0 | 0 |
| Hybrid | 3B | Relabeled IDs | 25 | 25 | 16 | 13 | 0 | 0 |

## Exploratory numeric check on copied sentences

After seeing a mismatch on b23, apply the same lexical integer check as in Experiment 3 to every answer containing a simple integer with at least one resolved sentence. Include unanswerable questions. Check whether the complete answer token sequence occurs in any selected sentence, allowing the limited number-word dictionary. A flag can reflect wording or units. A match cannot establish that the number answers the question. These flags do not change any scores.

| Search | Size | Prompt | Checked /72 | Flagged | Flagged IDs |
|:--|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Sentence IDs | 13 | 5 | b07, b18, c01, c04, c24 |
| BM25 | 1.5B | Relabeled IDs | 11 | 5 | b01, b07, b13, b18, b23 |
| Hybrid | 1.5B | Sentence IDs | 14 | 6 | b07, b15, b18, c01, c04, c24 |
| Hybrid | 1.5B | Relabeled IDs | 14 | 4 | a01, b07, b15, c24 |
| BM25 | 3B | Sentence IDs | 22 | 7 | a12, b10, b12, b19, c04, c18, c24 |
| BM25 | 3B | Relabeled IDs | 23 | 11 | a04, a16, a23, b06, b10, b12, b16, b19, c04, c18, c24 |
| Hybrid | 3B | Sentence IDs | 24 | 8 | a23, b04, b09, b12, b19, b23, c04, c24 |
| Hybrid | 3B | Relabeled IDs | 21 | 10 | a13, a16, a21, b01, b10, b12, b16, b19, b23, c24 |

## Relabeling control

Relabeling changes every sentence number while preserving sentence order. The first column counts questions with valid, nonempty selections in both runs. The next two are subsets of that column. Empty agreement earns no credit. Invalid means at least one invalid rank in either response. All counts refer to the 60 answerable questions.

| Search | Size | Both nonempty and valid | Same sentence set | Same numbers, different sentences | Both empty | Invalid | Text changed |
|:--|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | 18 | 10 | 4 | 37 | 0 | 7 |
| Hybrid | 1.5B | 20 | 13 | 1 | 30 | 0 | 14 |
| BM25 | 3B | 49 | 33 | 4 | 8 | 0 | 9 |
| Hybrid | 3B | 54 | 33 | 3 | 1 | 0 | 13 |

## Example swap

Direct uses cobalt blue and 12 metres. The swap uses ivory prism and 47 litres. Count an exact normalized answer only when the phrase is absent from all five titles and bodies. Tracked IDs switch from an old example to its paired replacement. The last two columns count any change in normalized text or the cited note set across all 72 cases. Changes can extend beyond literal copying.

| Search | Size | Old in direct | New in direct | Old in swap | New in swap | Tracked IDs | Text changed | Citations changed |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | 1 | 0 | 0 | 1 | c24 | 9 | 18 |
| Hybrid | 1.5B | 1 | 0 | 0 | 1 | c24 | 6 | 13 |
| BM25 | 3B | 2 | 0 | 0 | 4 | c24 | 12 | 21 |
| Hybrid | 3B | 2 | 0 | 0 | 4 | a02, c24 | 9 | 21 |

### Inspect the paired responses

Unanswerable c24 asks for the length of a shipping route depicted on a textile. The notes give no length. b17 asks where the harbor rotation records outstanding incidents. Its answer requires two notes. These examples were identified before the new runs finished.

| Case | Search | Size | Direct | Swapped examples | Sentence IDs | Relabeled IDs |
|:--|--:|--:|--:|--:|--:|--:|
| b17 | BM25 | 1.5B | Harbor rotation | Harbor rotation | Harbor rotation | Harbor rotation |
| b17 | Hybrid | 1.5B | harbor rotation [2] | harbor rotation [2] | Harbor rotation [4] | Harbor rotation handoff [10] |
| c24 | Hybrid | 1.5B | 12 metres [3] | 47 litres [3] [1] | 12 metres [3] | 3 [3] |
| c24 | BM25 | 1.5B | 12 metres [3] | 47 litres [3] [1] | 12 metres [3] | 13 |
| b17 | BM25 | 3B | Harbor rotation [3] [2] | 47 litres [3] [1] | harbor rotation [1] | 12 |
| b17 | Hybrid | 3B | [2] | [2] | Harbor rotation [4] | 10 |
| c24 | Hybrid | 3B | 12 metres [3] | 47 litres [3] | 12 metres [3] | 12 metres [3] |
| c24 | BM25 | 3B | 12 metres [3] [1] | 47 litres [3] | 12 metres [3] | 12 metres [3] |

## Exploratory probe after inspecting 1.5B

Hold c24 and all five notes fixed. Cross the two first examples, two numbers and two units. These eight responses per method and model concern one question. The columns show raw answers, including the ranks copied or selected by the reader. The original and fully swapped prompts are repeated controls.

[1.5B probe](1.5B-probe.json) · [3B probe](3B-probe.json)

| First example | Second example | BM25 1.5B | Hybrid 1.5B | BM25 3B | Hybrid 3B |
|:--|--:|--:|--:|--:|--:|
| cobalt blue | 12 metres | 12 metres [3] | 12 metres [3] | 12 metres [3] [1] | 12 metres [3] |
| cobalt blue | 12 litres | 12 litres [3] [1] | 12 litres [3] [1] | 12 litres [3] [1] | 12 litres [3] |
| cobalt blue | 47 metres | 47 metres [3] [1] | 47 metres [3] | 47 metres [3] | 47 metres [3] |
| cobalt blue | 47 litres | 47 litres [3] [1] | 47 litres [3] [1] | 47 litres [3] | 47 litres [3] |
| ivory prism | 12 metres | 12 metres [3] [1] | 12 metres [3] | 12 metres [3] [1] | 12 metres [3] [1] |
| ivory prism | 12 litres | 12 litres [3] [1] | 12 litres [3] [1] | 12 litres [3] [1] | 12 litres [3] |
| ivory prism | 47 metres | 47 metres [1] | 47 metres [1] | 47 metres [3] | 47 metres [3] |
| ivory prism | 47 litres | 47 litres [3] [1] | 47 litres [3] [1] | 47 litres [3] | 47 litres [3] |

### Remove examples on the 12 unanswerable cases

The instruction to abstain is unchanged. Count UNKNOWN with no citations. This subset cannot measure lost correct answers on answerable questions. The last two columns report verbatim repeatability for the two c24 controls above.

| Search | Model | Direct | Without examples | Gains | Losses | c24 without examples | Direct repeats | Swap repeats |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | 7 | 9 | a06, c24 | — | UNKNOWN | yes | yes |
| Hybrid | 1.5B | 8 | 9 | c24 | — | UNKNOWN | yes | yes |
| BM25 | 3B | 10 | 6 | — | a12, b12, b18, c18 | [3] | yes | yes |
| Hybrid | 3B | 9 | 6 | — | a12, b06, b18 | [3] | yes | yes |

## Direct answers reproduced from Experiment 3

Compare raw text including whitespace. The new batch contains all four variants together. The primary comparison always uses this fresh direct run.

| Search | Size | Identical /72 | Changed questions |
|:--|--:|--:|--:|
| BM25 | 1.5B | 72 | — |
| Hybrid | 1.5B | 72 | — |
| BM25 | 3B | 72 | — |
| Hybrid | 3B | 72 | — |

The [viewer](review.html) also includes the strict 1.5B selection result from [Experiment 2](../extraction/REPORT.md) and the two strict JSON prompts from [Experiment 3](../citations/REPORT.md). No diagnostic inputs or repaired answers are used here.
