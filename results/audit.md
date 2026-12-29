# Citation audit

A correct answer can hide a broken chain of evidence. This audit separates what the reader received from what it cited.

## Answer match and citation completeness

Each row partitions 60 answerable questions. A complete citation set includes every required note. Extra citations still fail the strict check in the [scorecard](REPORT.md).

| Context | Text matches, all cited | Text matches, missing notes | Text differs, all cited | Text differs, missing notes |
|:--|--:|--:|--:|--:|
| `bm25` | 14 | 12 | 8 | 26 |
| `graph_fusion` | 16 | 10 | 6 | 28 |

## Two notes needed

Each bridge question requires two notes. The first identifies an entity and the second supplies the requested fact. Each method passes five ranked notes to the same local reader.

| Context | Both notes retrieved | Both notes cited | Exact answer with exact sources |
|:--|--:|--:|--:|
| `bm25` | 11/12 | 0/12 | 0/12 |
| `graph_fusion` | 11/12 | 0/12 | 0/12 |

**Trace [b23](REPORT.md#b23--bridge).** Note B17 places Mossrelay recovery drills in the thistle enclave. Note B19 sets its grace period to 90 minutes. Read the brackets as positions in each row, starting at one.

| Context | Ranked notes | Reader output | Cited | Missing |
|:--|:--|:--|:--|:--|
| `bm25` | B19, B17, B18, B10, B01 | `90 minutes [1]` | B19 | B17 |
| `graph_fusion` | B17, B19, B15, B18, B16 | `90 minutes [3]` | B15 | B17, B19 |

A separate failure occurs when both methods omit required evidence from the top five. Cases with this retrieval gap include [a23](REPORT.md#a23--bridge).

## Matching text with a citation error

The denominator is 60 answerable questions per run. Each matching answer with a source error falls in exactly one column.

| Context | Exact text | No citation | Partial set | Wrong source | Exact text and sources |
|:--|--:|--:|--:|--:|--:|
| `bm25` | 26 | 6 | 6 | 0 | 14 |
| `graph_fusion` | 26 | 5 | 4 | 1 | 16 |

### Graph fusion · 10 cases

**None** means the answer has no parsed citations. A **partial** set contains only required sources but omits at least one. A **wrong** source means at least one unexpected or invalid citation. The last column compares the same question with BM25.

| Case | Reader output | Required | Cited | Error | BM25 error |
|:--|:--|:--|:--|:--|:--|
| [a03](REPORT.md#a03--paraphrase) | `blue folio` | A03 | — | none | none |
| [a05](REPORT.md#a05--bridge) | `Juniper shed [1]` | A01, A02 | A01 | partial | partial |
| [a17](REPORT.md#a17--bridge) | `Copper binder [3]` | A11, A12 | A12 | partial | partial |
| [b22](REPORT.md#b22--conflict) | `14` | B18 | — | none | none |
| [b23](REPORT.md#b23--bridge) | `90 minutes [3]` | B17, B19 | B15 | wrong | partial |
| [c02](REPORT.md#c02--paraphrase) | `Lighthouse` | C01 | — | none | none |
| [c05](REPORT.md#c05--bridge) | `Charcoal felt [4]` | C01, C02 | C02 | partial | partial |
| [c08](REPORT.md#c08--paraphrase) | `star fracture` | C06 | — | none | none |
| [c10](REPORT.md#c10--conflict) | `Directional horns` | C10 | — | none | none |
| [c11](REPORT.md#c11--bridge) | `cork wedges [1]` | C06, C07 | C07 | partial | partial |

Additional BM25 cases with matching text and a citation error include [c14](REPORT.md#c14--paraphrase) (none), [c17](REPORT.md#c17--bridge) (partial).

## Scope and replay

The [reader](../reader.py) numbers notes from one within each ranked context. The [scorer](../benchmark.py) compares case-folded word tokens and the exact set of cited note IDs. Repeated references count once. A matching set alone does not establish that a passage supports a claim. The [full report](REPORT.md) scores abstention separately.

These are synthetic questions with a single recorded generation per context from Qwen2.5 1.5B Instruct (4-bit). The counts describe this fixture only. They cannot isolate a causal effect of ranking order on the reader.

Run `python3 audit.py --check` from the repository root to validate the stored [rankings](retrieval.json) and [answers](answers.json) and compare this file with a fresh rendering. Run `python3 audit.py` to regenerate it offline.
