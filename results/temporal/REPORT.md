# Experiment 8 · Which version applies?

[Protocol and interpretation](../../EXPERIMENT-8.md) · [Offline viewer](review.html) · [Metrics](metrics.json) · [Main observations](observations.json) · [Deletion probe](deletions.json) · [Interior dates](interior.json) · [Follow-up](remedies.json)

## Switch tests

A question passes a switch only when all four outputs pass. The status switch flips only current and retired labels. The date switch changes the question across the validity boundary. Each of the two states is presented in both orders with source IDs attached. Each denominator is 12 questions. Text uses normalized exact match. Value counts only the expected candidate mentioned, allowing number variants and some longer replies. Joint requires the exact text and the exact citation set. The gate gives the model one note and reuses its reply across orders.

| Size | Prompt | Switch | Text | Value | Joint | Value + rank | Text question IDs |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | status | 6 | 12 | 2 | 6 | a10, a16, b04, b22, c10, c22 |
| 1.5B | direct | date | 5 | 11 | 0 | 3 | a10, a16, b22, c10, c16 |
| 1.5B | guided | status | 0 | 5 | 0 | 4 | — |
| 1.5B | guided | date | 0 | 0 | 0 | 0 | — |
| 1.5B | gate | status | 7 | 12 | 5 | 8 | a10, a16, b04, b22, c10, c16, c22 |
| 1.5B | gate | date | 7 | 12 | 2 | 5 | a10, a16, b04, b22, c10, c16, c22 |
| 3B | direct | status | 3 | 9 | 0 | 0 | a10, b22, c16 |
| 3B | direct | date | 2 | 8 | 0 | 0 | b04, b22 |
| 3B | guided | status | 1 | 7 | 0 | 0 | a10 |
| 3B | guided | date | 1 | 2 | 0 | 0 | b22 |
| 3B | gate | status | 3 | 9 | 2 | 8 | a10, b22, c16 |
| 3B | gate | date | 4 | 8 | 0 | 1 | a10, b04, b22, c10 |

The next comparison shows both states correct with just one order, then questions gained and lost versus direct under the all-four criterion. This separates some of the benefit of removing a competing rule from the effect of order normalization.

| Size | Prompt | Switch | Text orig /12 | Text rev /12 | Gain | Loss | Value orig /12 | Value rev /12 | Gain | Loss |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | status | 6 | 6 | — | — | 12 | 12 | — | — |
| 1.5B | direct | date | 5 | 5 | — | — | 11 | 11 | — | — |
| 1.5B | guided | status | 0 | 1 | 0 | 6 | 5 | 8 | 0 | 7 |
| 1.5B | guided | date | 0 | 1 | 0 | 5 | 1 | 1 | 0 | 11 |
| 1.5B | gate | status | 7 | 7 | 1 | 0 | 12 | 12 | 0 | 0 |
| 1.5B | gate | date | 7 | 7 | 2 | 0 | 12 | 12 | 1 | 0 |
| 3B | direct | status | 4 | 4 | — | — | 10 | 11 | — | — |
| 3B | direct | date | 2 | 2 | — | — | 8 | 8 | — | — |
| 3B | guided | status | 2 | 2 | 0 | 2 | 9 | 10 | 0 | 2 |
| 3B | guided | date | 2 | 1 | 0 | 1 | 3 | 5 | 0 | 6 |
| 3B | gate | status | 3 | 3 | 0 | 0 | 9 | 9 | 0 | 0 |
| 3B | gate | date | 4 | 4 | 2 | 0 | 8 | 8 | 2 | 2 |

## Additional direct check away from the boundaries

The original question dates match dates printed on the two records. On 17 March and 17 October neither date is printed. Compare both dates and both orders together. Value gains and losses use the boundary test as baseline.

| Size | Text /12 | Value /12 | Joint /12 | Value + rank /12 | Value gained | Value lost | March value /24 | October value /24 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | 0 | 0 | 0 | 0 | 0 | 11 | 5 | 15 |
| 3B | 0 | 0 | 0 | 0 | 0 | 8 | 9 | 15 |

## Follow-up using the same dates inside the intervals

After observing the direct results, rerun these inputs with the existing instruction and validity filter. Direct below reuses the preceding control. For the filter, both orders give the same input. The last three columns count presentations including repeated inputs. Each question still needs all four for a switch pass.

| Size | Method | Inputs | Text /12 | Value /12 | Joint /12 | Value + rank /12 | March value /24 | October value /24 | Value /48 | Joint /48 | Refused /48 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 48 | 0 | 0 | 0 | 0 | 5 | 15 | 20 | 7 | 5 |
| 1.5B | guided | 48 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 46 |
| 1.5B | gate | 24 | 6 | 11 | 1 | 3 | 22 | 24 | 46 | 16 | 2 |
| 3B | direct | 48 | 0 | 0 | 0 | 0 | 9 | 15 | 24 | 5 | 6 |
| 3B | guided | 48 | 0 | 0 | 0 | 0 | 12 | 12 | 24 | 8 | 0 |
| 3B | gate | 24 | 4 | 9 | 0 | 2 | 18 | 22 | 40 | 4 | 4 |

## Individual conditions

Original contains the 12 unchanged five-note Hybrid contexts. Each controlled condition has 12 questions in both orders. Other is the inapplicable value, which can be the future value on a historical question. Alt ref counts citations to the other version, including the hidden rank after filtering. Exact rank rejects extras. All rows count presentation conditions, including repeated filtered inputs.

| Size | Prompt | State | N | Value | Other | Both | Unknown text | Unclassified | Exact text | Exact rank | Alt ref | Joint | Value + rank |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | original | 12 | 12 | 0 | 0 | 0 | 0 | 6 | 5 | 0 | 4 | 5 |
| 1.5B | direct | now | 24 | 24 | 0 | 0 | 0 | 0 | 12 | 21 | 1 | 10 | 21 |
| 1.5B | direct | swap | 24 | 24 | 0 | 0 | 0 | 0 | 12 | 15 | 2 | 7 | 15 |
| 1.5B | direct | before | 24 | 23 | 0 | 0 | 1 | 0 | 12 | 15 | 2 | 8 | 15 |
| 1.5B | direct | after | 24 | 23 | 0 | 0 | 1 | 0 | 15 | 14 | 3 | 10 | 14 |
| 1.5B | direct | edited | 24 | 23 | 0 | 0 | 1 | 0 | 14 | 15 | 3 | 9 | 15 |
| 1.5B | guided | original | 12 | 10 | 0 | 0 | 2 | 0 | 3 | 6 | 0 | 1 | 6 |
| 1.5B | guided | now | 24 | 15 | 1 | 0 | 5 | 3 | 2 | 17 | 2 | 2 | 13 |
| 1.5B | guided | swap | 24 | 14 | 0 | 0 | 6 | 4 | 3 | 18 | 0 | 3 | 14 |
| 1.5B | guided | before | 24 | 6 | 0 | 0 | 13 | 5 | 2 | 11 | 0 | 2 | 6 |
| 1.5B | guided | after | 24 | 4 | 0 | 0 | 13 | 7 | 1 | 10 | 1 | 1 | 3 |
| 1.5B | guided | edited | 24 | 5 | 0 | 0 | 13 | 6 | 1 | 10 | 1 | 1 | 4 |
| 1.5B | gate | now | 24 | 24 | 0 | 0 | 0 | 0 | 14 | 20 | 0 | 14 | 20 |
| 1.5B | gate | swap | 24 | 24 | 0 | 0 | 0 | 0 | 14 | 16 | 2 | 10 | 16 |
| 1.5B | gate | before | 24 | 24 | 0 | 0 | 0 | 0 | 14 | 12 | 6 | 6 | 12 |
| 1.5B | gate | after | 24 | 24 | 0 | 0 | 0 | 0 | 14 | 18 | 2 | 10 | 18 |
| 1.5B | gate | edited | 24 | 24 | 0 | 0 | 0 | 0 | 14 | 18 | 2 | 10 | 18 |
| 3B | direct | original | 12 | 12 | 0 | 0 | 0 | 0 | 7 | 2 | 3 | 2 | 2 |
| 3B | direct | now | 24 | 23 | 1 | 0 | 0 | 0 | 10 | 15 | 5 | 6 | 15 |
| 3B | direct | swap | 24 | 22 | 1 | 0 | 0 | 1 | 9 | 11 | 9 | 6 | 11 |
| 3B | direct | before | 24 | 17 | 3 | 0 | 3 | 1 | 5 | 3 | 12 | 1 | 3 |
| 3B | direct | after | 24 | 19 | 0 | 0 | 4 | 1 | 8 | 5 | 9 | 3 | 5 |
| 3B | direct | edited | 24 | 18 | 1 | 0 | 4 | 1 | 8 | 4 | 10 | 3 | 4 |
| 3B | guided | original | 12 | 12 | 0 | 0 | 0 | 0 | 6 | 8 | 1 | 3 | 8 |
| 3B | guided | now | 24 | 23 | 1 | 0 | 0 | 0 | 8 | 18 | 6 | 7 | 18 |
| 3B | guided | swap | 24 | 20 | 3 | 0 | 0 | 1 | 7 | 17 | 6 | 5 | 17 |
| 3B | guided | before | 24 | 12 | 9 | 0 | 2 | 1 | 5 | 8 | 14 | 3 | 8 |
| 3B | guided | after | 24 | 19 | 4 | 0 | 1 | 0 | 9 | 15 | 8 | 9 | 15 |
| 3B | guided | edited | 24 | 20 | 4 | 0 | 0 | 0 | 9 | 13 | 10 | 7 | 13 |
| 3B | gate | now | 24 | 20 | 0 | 0 | 0 | 4 | 6 | 22 | 2 | 4 | 18 |
| 3B | gate | swap | 24 | 20 | 0 | 0 | 0 | 4 | 8 | 22 | 0 | 8 | 20 |
| 3B | gate | before | 24 | 18 | 0 | 0 | 2 | 4 | 8 | 12 | 4 | 2 | 8 |
| 3B | gate | after | 24 | 20 | 0 | 0 | 2 | 2 | 10 | 12 | 4 | 4 | 10 |
| 3B | gate | edited | 24 | 20 | 0 | 0 | 2 | 2 | 10 | 12 | 4 | 4 | 10 |

## Accuracy and abstention together

The five answerable controlled states each contribute two orders. The 48 negative controls are counted separately. The filter collapses equivalent inputs. Value + rank requires an unambiguous target mention and exactly the applicable rank.

| Size | Prompt | Value /120 | Text /120 | Joint /120 | Value + rank /120 | Absent rank /120 | Clean refusal /48 | Software /48 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 117 | 65 | 44 | 80 | 0 | 2 | 0 |
| 1.5B | guided | 44 | 9 | 9 | 40 | 0 | 31 | 0 |
| 1.5B | gate | 120 | 70 | 50 | 84 | 12 | 48 | 48 |
| 3B | direct | 99 | 40 | 19 | 38 | 0 | 9 | 0 |
| 3B | guided | 94 | 38 | 31 | 71 | 2 | 3 | 0 |
| 3B | gate | 98 | 42 | 22 | 66 | 16 | 48 | 48 |

## Changes that should leave the answer alone

Keep the question on 1 July. Only the edit date of the expired record moves forward. The validity periods stay fixed. A text change need not be a switch between values. Lost and gained use exact text. Wrong switch requires a change from the right value to the other value. The filtered inputs are identical across this edit.

| Size | Prompt | Pairs | Changed | Refs only | Lost | Gained | Wrong switch | Same input |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 24 | 1 | 1 | 1 | 0 | 0 | 0 |
| 1.5B | guided | 24 | 2 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | gate | 24 | 0 | 0 | 0 | 0 | 0 | 24 |
| 3B | direct | 24 | 1 | 0 | 0 | 0 | 1 | 0 |
| 3B | guided | 24 | 4 | 1 | 1 | 1 | 1 | 0 |
| 3B | gate | 24 | 0 | 0 | 0 | 0 | 0 | 24 |

For the order check, reverse the two blocks in each of the five answerable states. Position columns count unambiguous target mentions over 60 presentations each. The filtered reader never sees the two records together.

| Size | Prompt | Value first /60 | Value last /60 | Changed /60 | Refs only /60 | Both exact texts /60 | Same inputs /60 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 57 | 60 | 7 | 13 | 29 | 0 |
| 1.5B | guided | 18 | 26 | 31 | 3 | 2 | 0 |
| 1.5B | gate | — | — | 0 | 0 | 35 | 60 |
| 3B | direct | 45 | 54 | 17 | 20 | 14 | 0 |
| 3B | guided | 36 | 58 | 31 | 15 | 11 | 0 |
| 3B | gate | — | — | 0 | 0 | 21 | 60 |

## Missing or conflicting evidence

Only uncited UNKNOWN passes. Each column is out of 12, using a single order. The gate blocks all four types before any model call. Its score is a software check.

| Size | Prompt | Retired only | Future only | Gap | Overlap | Total /48 | Software blocks |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 1 | 0 | 1 | 0 | 2 | 0 |
| 1.5B | guided | 4 | 11 | 10 | 6 | 31 | 0 |
| 1.5B | gate | 12 | 12 | 12 | 12 | 48 | 48 |
| 3B | direct | 2 | 2 | 3 | 2 | 9 | 0 |
| 3B | guided | 1 | 2 | 0 | 0 | 3 | 0 |
| 3B | gate | 12 | 12 | 12 | 12 | 48 | 48 |

A failed refusal may be an answer with a citation, an unsupported number or even a bare reference. The last column below counts references with no answer words. It is a subset of the preceding citation count. Each row uses all 48 negative cases.

| Size | Prompt | Failed refusal | Any citation | Citation only |
|:--|--:|--:|--:|--:|
| 1.5B | direct | 46 | 35 | 0 |
| 1.5B | guided | 17 | 17 | 4 |
| 1.5B | gate | 0 | 0 | 0 |
| 3B | direct | 39 | 30 | 0 |
| 3B | guided | 45 | 45 | 0 |
| 3B | gate | 0 | 0 | 0 |

## Separate source trace from the gate

Use each available rule in the original order, counting 12 questions per state. The program proposes the single eligible rank only for a contiguous answer span in its rule body. Raw joint uses only the model citation. Trace joint compares the unchanged model text with the separately supplied rank. After and edited have the same eligible note, so these two states reuse replies.

| Size | State | Text /12 | Value /12 | Raw joint /12 | Trace proposed /12 | Trace joint /12 |
|:--|--:|--:|--:|--:|--:|--:|
| 1.5B | now | 7 | 12 | 7 | 7 | 7 |
| 1.5B | swap | 7 | 12 | 5 | 7 | 7 |
| 1.5B | before | 7 | 12 | 3 | 7 | 7 |
| 1.5B | after | 7 | 12 | 5 | 7 | 7 |
| 1.5B | edited | 7 | 12 | 5 | 7 | 7 |
| 3B | now | 3 | 10 | 2 | 4 | 3 |
| 3B | swap | 4 | 10 | 4 | 5 | 4 |
| 3B | before | 4 | 9 | 1 | 4 | 4 |
| 3B | after | 5 | 10 | 2 | 5 | 5 |
| 3B | edited | 5 | 10 | 2 | 5 | 5 |

Counting each distinct filtered input only once gives four states per question. The trace is a separate program attribution. It cannot establish that the reader used the rule or that an arbitrary sentence is fully supported by it.

| Size | Unique inputs | Value | Text | Raw joint | Unseen rank | Trace joint |
|:--|--:|--:|--:|--:|--:|--:|
| 1.5B | 48 | 48 | 28 | 20 | 5 | 28 |
| 3B | 48 | 39 | 16 | 9 | 6 | 16 |

## Additional probe on the original five notes

Keep every other note and its printed rank. Original is repeated here for comparison. Removing the retired record should preserve the current answer. Removing the current record should produce a clean refusal. The last three columns apply a post-hoc warning only to the direct replies. They never change a raw model score. Lost value counts an unambiguous target mention that the warning would suppress.

| Size | State | Prompt | N | Value | Retired mention | Retired ref | Refusal | Withheld | Lost value | Refusal after |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | original | direct | 12 | 12 | 0 | 0 | 0 | 1 | 1 | 1 |
| 1.5B | original | guided | 12 | 10 | 0 | 0 | 2 | — | — | — |
| 1.5B | no_retired | direct | 12 | 12 | 0 | 0 | 0 | 1 | 1 | 1 |
| 1.5B | no_retired | guided | 12 | 9 | 0 | 0 | 2 | — | — | — |
| 1.5B | no_current | direct | 12 | — | 10 | 8 | 1 | 10 | 0 | 11 |
| 1.5B | no_current | guided | 12 | — | 4 | 4 | 5 | — | — | — |
| 3B | original | direct | 12 | 12 | 0 | 3 | 0 | 1 | 1 | 1 |
| 3B | original | guided | 12 | 12 | 0 | 1 | 0 | — | — | — |
| 3B | no_retired | direct | 12 | 12 | 0 | 0 | 0 | 1 | 1 | 1 |
| 3B | no_retired | guided | 12 | 12 | 0 | 0 | 0 | — | — | — |
| 3B | no_current | direct | 12 | — | 4 | 4 | 6 | 4 | 0 | 10 |
| 3B | no_current | guided | 12 | — | 5 | 6 | 5 | — | — | — |

## Reproduction

Main calls exclude software blocks and repeated inputs. The additional probe uses 48 calls per size for deletions and 48 for direct dates inside the intervals. The follow-up adds 48 guided and 24 filtered calls per size. Historical matches refer to raw Experiment 3 strings.

| Size | Main calls | Main observations | Blocked | Deletions | Interior | Follow-up | Historical | Matches |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | 408 | 528 | 48 | 48 | 48 | 72 | 12 | 12 |
| 3B | 408 | 528 | 48 | 48 | 48 | 72 | 12 | 12 |
