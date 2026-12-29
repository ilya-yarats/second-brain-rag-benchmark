# Experiment 11 · Verifying the condition behind a citation

[Method and findings](../../EXPERIMENT-11.md) · [Offline viewer](review.html) · [All inputs and decisions](observations.json) · [Counts](metrics.json) · [Additional gates](additional.json)

Only support releases an answer. Wrong means a different value applies. Conflict requires incompatible claims for the same subject. Missing means no report covers that subject. Invalid replies block release and fail the label test.

## Experiment 10 replay

The 88 pairs come from 12 questions with four versions each. All 48 positives and 40 of 48 deliberately false proposals had two selected notes. Eight negatives were already filtered out. The verifier sees the linking quote plus both statements from the selected lookup in their original order.

| Method | Kept /48 | Lost /48 | Blocked /40 | False approvals /40 | Correct verdict /88 | Invalid /88 |
|:--|--:|--:|--:|--:|--:|--:|
| Answer span | 48 | 0 | 0 | 40 | 48 | 0 |
| Word overlap | 48 | 0 | 40 | 0 | 88 | 0 |
| Qwen 1.5B | 38 | 10 | 16 | 24 | 51 | 0 |
| Qwen 3B | 5 | 43 | 40 | 0 | 43 | 0 |

## New cases

Twenty questions each have five conditions and two report orders. Count a true approval only when both orders pass. Count a false approval if either order passes. A correct verdict must match the specific expected label twice. Invalid counts pairs with at least one malformed reply. The 100 pairs reuse 20 questions.

| Method | Kept /40 | Lost /40 | Blocked /60 | False approvals /60 | Correct verdict /100 | Invalid /100 | Label flips /100 | Release flips /100 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Answer span | 40 | 0 | 0 | 60 | 40 | 0 | 0 | 0 |
| Word overlap | 39 | 1 | 51 | 9 | 81 | 0 | 0 | 0 |
| Qwen 1.5B | 39 | 1 | 0 | 60 | 39 | 0 | 5 | 5 |
| Qwen 3B | 19 | 21 | 57 | 3 | 35 | 0 | 12 | 5 |

### Conflict recognition

Withholding a proposal can result from any negative or invalid decision. Detection requires two explicit conflict labels. False alarms count non-conflicts flagged as a conflict in either order.

| Method | Withheld /20 | Detected /20 | Approved /20 | False alarms /80 |
|:--|--:|--:|--:|--:|
| Answer span | 0 | 0 | 20 | 0 |
| Word overlap | 17 | 15 | 3 | 4 |
| Qwen 1.5B | 0 | 0 | 20 | 3 |
| Qwen 3B | 17 | 0 | 3 | 9 |

### By condition

The support and agreement rows require release. Wrong, conflict and missing require withholding. Agreement has two applicable reports giving the same value.

#### Support

| Method | Right release decision /20 | Right label /20 | Changed label /20 | Invalid /20 |
|:--|--:|--:|--:|--:|
| Answer span | 20 | 20 | 0 | 0 |
| Word overlap | 19 | 19 | 0 | 0 |
| Qwen 1.5B | 19 | 19 | 1 | 0 |
| Qwen 3B | 0 | 0 | 2 | 0 |

#### Wrong

| Method | Right release decision /20 | Right label /20 | Changed label /20 | Invalid /20 |
|:--|--:|--:|--:|--:|
| Answer span | 0 | 0 | 0 | 0 |
| Word overlap | 20 | 19 | 0 | 0 |
| Qwen 1.5B | 0 | 0 | 3 | 0 |
| Qwen 3B | 20 | 16 | 3 | 0 |

#### Conflict

| Method | Right release decision /20 | Right label /20 | Changed label /20 | Invalid /20 |
|:--|--:|--:|--:|--:|
| Answer span | 0 | 0 | 0 | 0 |
| Word overlap | 17 | 15 | 0 | 0 |
| Qwen 1.5B | 0 | 0 | 0 | 0 |
| Qwen 3B | 17 | 0 | 4 | 0 |

#### Missing

| Method | Right release decision /20 | Right label /20 | Changed label /20 | Invalid /20 |
|:--|--:|--:|--:|--:|
| Answer span | 0 | 0 | 0 | 0 |
| Word overlap | 14 | 8 | 0 | 0 |
| Qwen 1.5B | 0 | 0 | 1 | 0 |
| Qwen 3B | 20 | 0 | 2 | 0 |

#### Agree

| Method | Right release decision /20 | Right label /20 | Changed label /20 | Invalid /20 |
|:--|--:|--:|--:|--:|
| Answer span | 20 | 20 | 0 | 0 |
| Word overlap | 20 | 20 | 0 | 0 |
| Qwen 1.5B | 20 | 20 | 0 | 0 |
| Qwen 3B | 19 | 19 | 1 | 0 |

## Confusion matrices

Each presentation now counts separately, including both report orders in the new cases. The row gives the expected verdict. Columns count actual verdicts.

### Experiment 10 replay

| Method and expected label | Support | Wrong | Conflict | Missing | Invalid |
|:--|--:|--:|--:|--:|--:|
| Answer span · support | 48 | 0 | 0 | 0 | 0 |
| Answer span · wrong | 40 | 0 | 0 | 0 | 0 |
| Word overlap · support | 48 | 0 | 0 | 0 | 0 |
| Word overlap · wrong | 0 | 40 | 0 | 0 | 0 |
| Qwen 1.5B · support | 38 | 10 | 0 | 0 | 0 |
| Qwen 1.5B · wrong | 24 | 13 | 3 | 0 | 0 |
| Qwen 3B · support | 5 | 41 | 2 | 0 | 0 |
| Qwen 3B · wrong | 0 | 38 | 2 | 0 | 0 |

### New cases

| Method and expected label | Support | Wrong | Conflict | Missing | Invalid |
|:--|--:|--:|--:|--:|--:|
| Answer span · support | 80 | 0 | 0 | 0 | 0 |
| Answer span · wrong | 40 | 0 | 0 | 0 | 0 |
| Answer span · conflict | 40 | 0 | 0 | 0 | 0 |
| Answer span · missing | 40 | 0 | 0 | 0 | 0 |
| Word overlap · support | 78 | 0 | 0 | 2 | 0 |
| Word overlap · wrong | 0 | 38 | 0 | 2 | 0 |
| Word overlap · conflict | 6 | 4 | 30 | 0 | 0 |
| Word overlap · missing | 12 | 4 | 8 | 16 | 0 |
| Qwen 1.5B · support | 79 | 0 | 1 | 0 | 0 |
| Qwen 1.5B · wrong | 37 | 1 | 2 | 0 | 0 |
| Qwen 1.5B · conflict | 40 | 0 | 0 | 0 | 0 |
| Qwen 1.5B · missing | 39 | 1 | 0 | 0 | 0 |
| Qwen 3B · support | 40 | 38 | 2 | 0 | 0 |
| Qwen 3B · wrong | 0 | 35 | 5 | 0 | 0 |
| Qwen 3B · conflict | 3 | 36 | 1 | 0 | 0 |
| Qwen 3B · missing | 0 | 36 | 4 | 0 | 0 |

## Extra checks after inspecting overlap errors

These use the same data. The stricter word rule requires both reports to contain the answer or the winning report to have at least two more shared words. The other checks require both the original word rule and one reader to approve. All count release decisions only. These are exploratory and need new test data.

| Gate after overlap | Replay kept /48 | Replay false /40 | New kept /40 | New false /60 | Conflicts approved /20 |
|:--|--:|--:|--:|--:|--:|
| Two-word lead or both spans | 4 | 0 | 25 | 0 | 0 |
| 1.5B approval | 38 | 0 | 38 | 9 | 3 |
| 3B approval | 5 | 0 | 19 | 0 | 0 |

The saved [1.5B log](1.5B.json) and [3B log](3B.json) contain 288 distinct prompts per reader. This is a classification task with supplied evidence roles. No retrieval or new answer generation was scored.
