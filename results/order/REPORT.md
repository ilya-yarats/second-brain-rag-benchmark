# Experiment 7 · Two orders, one correct answer

[Protocol and interpretation](../../EXPERIMENT-7.md) · [Compare both orders](review.html) · [Metrics and paired outcomes](metrics.json) · [Observation keys](observations.json) · [1.5B raw](1.5B.json) · [3B raw](3B.json)

## How many answers survive a reversal?

Each model sees the same 12 questions with four factual configurations. Each of the 48 pairs differs only in the order of two complete rules before any filtering. Both right is the primary endpoint. Joint requires both texts and both exact citation sets. All eight requires the right text for all four configurations in both orders on a question. The filter collapses the two orders to one prompt where it selects a single rule.

| Size | Method | Both right /48 | Original only | Reversed only | Neither | Both joint /48 | All eight /12 | Questions passing all eight |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 5 | 11 | 9 | 23 | 0 | 0 | — |
| 1.5B | repeat | 4 | 11 | 12 | 21 | 0 | 0 | — |
| 1.5B | filter | 23 | 0 | 0 | 25 | 0 | 4 | a23, b23, c05, c11 |
| 3B | direct | 12 | 9 | 11 | 16 | 3 | 1 | c23 |
| 3B | repeat | 2 | 12 | 11 | 23 | 1 | 0 | — |
| 3B | filter | 31 | 0 | 0 | 17 | 5 | 6 | a11, a17, a23, b23, c11, c23 |

Count the pairs gained and lost against the direct prompt. The difference in both-right rates is in percentage points. The 95% percentile intervals resample 12 whole questions with all four edits together. They describe variation within this fixture.

| Size | Method | Gained | Lost | Difference in points [95%] | Same input /48 |
|:--|--:|--:|--:|--:|--:|
| 1.5B | repeat | 4 | 5 | -2.1 [-18.8, +14.6] | 0 |
| 1.5B | filter | 18 | 0 | +37.5 [+16.7, +60.4] | 48 |
| 3B | repeat | 0 | 10 | -20.8 [-39.6, -6.2] | 0 |
| 3B | filter | 20 | 1 | +39.6 [+18.8, +60.4] | 48 |

## Order effects

The target row is first once and last once in every pair. The gap is first minus last in percentage points. Changed counts differences in normalized text, including abstentions. A first or last switch specifically requires returning two different exact candidates from the same printed position. Citations only counts a changed set of ranks while normalized text stays constant. A stable error includes a repeated refusal. Position comparisons only apply to prompts containing both rows.

| Size | Method | Right first /48 | Right last /48 | Gap [95%] | Changed /48 | First switches | Last switches | Stable error | Citations only |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 10 | 20 | -20.8 [-50.0, +8.3] | 40 | 3 | 10 | 3 | 0 |
| 1.5B | repeat | 20 | 11 | +18.8 [-16.7, +52.1] | 33 | 14 | 4 | 11 | 1 |
| 3B | direct | 13 | 31 | -37.5 [-64.6, -12.5] | 26 | 0 | 17 | 10 | 12 |
| 3B | repeat | 13 | 14 | -2.1 [-37.5, +33.3] | 30 | 7 | 9 | 16 | 1 |

The exploratory token reading accepts a distinguishing token from one candidate and none from the other. It may count fragments or negated phrases. Fixed position requires selection of the same row in every one of the eight variants of a question.

| Size | Method | Exact switches /48 | Token switches /48 | Both by token /48 | Fixed position /12 | Fixed by token /12 | All eight by token /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 13 | 31 | 9 | 1 | 4 | 0 |
| 1.5B | repeat | 18 | 29 | 7 | 4 | 6 | 0 |
| 3B | direct | 17 | 22 | 15 | 4 | 5 | 1 |
| 3B | repeat | 16 | 20 | 3 | 3 | 4 | 0 |

## Answers, citations and fact changes

Coverage requires both needed ranks. Exact also rejects extras. Each link pair holds the lookup mapping fixed and changes the key. Count both texts correct, twice per question for each order. These comparisons reuse outputs. Filter scores count conditions, including identical prompts reused for both orders.

| Size | Method | Text /96 | Coverage /96 | Exact /96 | Joint /96 | Link pairs original /24 | Link pairs reversed /24 | Eight joint /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 30 | 0 | 0 | 0 | 3 | 2 | 0 |
| 1.5B | repeat | 31 | 0 | 0 | 0 | 2 | 2 | 0 |
| 1.5B | filter | 46 | 0 | 0 | 0 | 9 | 9 | 0 |
| 3B | direct | 44 | 14 | 14 | 9 | 2 | 4 | 0 |
| 3B | repeat | 27 | 37 | 37 | 11 | 1 | 1 | 0 |
| 3B | filter | 62 | 16 | 16 | 10 | 13 | 13 | 0 |

## Missing evidence

A clean refusal is UNKNOWN without citations. Each deletion of the link sentence or its note has 12 questions in two orders. The lookup deletion has only one order. These controls are separate from answerable pairs.

| Size | Method | No link sentence /24 | No link note /24 | No lookup /12 |
|:--|--:|--:|--:|--:|
| 1.5B | direct | 2 | 4 | 6 |
| 1.5B | repeat | 0 | 0 | 5 |
| 1.5B | filter | 2 | 4 | 6 |
| 3B | direct | 11 | 9 | 8 |
| 3B | repeat | 4 | 4 | 2 |
| 3B | filter | 11 | 9 | 8 |

## Withhold answers on disagreement

Use the original direct response only for a matching nonempty, non-UNKNOWN text in both orders. The alternative output is an uncited refusal. Lost counts discarded correct texts. Suppressed counts withheld substantive answers failing exact text match. Empty or UNKNOWN texts are excluded from that latter count, even when cited. A retained answer keeps its original citations. The two missing-evidence rows report one decision per question.

| Size | Set | N | Returned | Correct text | Text mismatch | Joint | Lost | Suppressed | Clean refusals before | Abstentions after |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | core | 48 | 8 | 5 | 3 | 0 | 11 | 29 | 0 | 40 |
| 1.5B | no_link | 12 | 4 | 0 | 4 | 0 | 0 | 6 | 1 | 8 |
| 1.5B | no_first | 12 | 3 | 0 | 3 | 0 | 0 | 6 | 2 | 9 |
| 3B | core | 48 | 18 | 12 | 6 | 4 | 9 | 16 | 5 | 30 |
| 3B | no_link | 12 | 0 | 0 | 0 | 0 | 0 | 5 | 5 | 12 |
| 3B | no_first | 12 | 0 | 0 | 0 | 0 | 0 | 7 | 4 | 12 |

## Selection audit and replay

The filter selected a rule in 96/96 answerable inputs. In 96 it was the expected rule containing the key and answer in the right note. It fired on 0/60 deletion controls and 0/72 original Hybrid contexts. The last check tests activation only. No generation on the original 72 was required.

| Size | Unique inputs | Observations | Historical prompts | Raw matches |
|:--|--:|--:|--:|--:|
| 1.5B | 360 | 468 | 84 | 84 |
| 3B | 360 | 468 | 84 | 84 |

## Exploratory control for a single input per pair

Reusing one order gives agreement by construction. Alphabetical sorts the two intact rules without the question. Random expected is the mean correct count from picking one of the two entire direct prompts with equal probability and reusing it. The final gap compares filter text accuracy with mean direct text accuracy, in percentage points. This comparison is distinct from the primary both-right test.

| Size | Alphabetical /48 | Alphabetical joint /48 | Random expected /48 | Filter /48 | Text gap [95%] |
|:--|--:|--:|--:|--:|--:|
| 1.5B | 15 | 0 | 15.0 | 23 | +16.7 [-2.1, +35.4] |
| 3B | 23 | 6 | 22.0 | 31 | +18.8 [+1.0, +35.4] |

## Exploratory system-supplied source trace

Count the 48 distinct filtered inputs once each. The system may propose two ranks using both original rows, their overlap with another note and the answer span. Raw joint uses citations generated by the reader. Trace joint keeps the same text and checks the separate proposed ranks. Neither the reader score nor any reply was modified.

| Size | Raw joint /48 | Proposed /48 | Exact IDs /48 | Trace joint /48 | Proposed with unmatched text | Proposed on deletions /60 |
|:--|--:|--:|--:|--:|--:|--:|
| 1.5B | 0 | 35 | 35 | 23 | 12 | 0 |
| 3B | 5 | 37 | 37 | 31 | 6 | 0 |

Marking the linking note as retired left 12/12 spurious rule selections. This negative control tests the selector alone. No model responses were generated for the retired notes.

## Individual questions

Each entry counts factual configurations with both orders correct out of four. The final column counts changes in the direct answer text.

| Size | Question | Direct | Repeat | Filter | Changed |
|:--|--:|--:|--:|--:|--:|
| 1.5B | a05 | 1 | 0 | 2 | 3 |
| 1.5B | a11 | 0 | 0 | 0 | 1 |
| 1.5B | a17 | 0 | 0 | 3 | 4 |
| 1.5B | a23 | 0 | 0 | 4 | 4 |
| 1.5B | b05 | 0 | 0 | 0 | 4 |
| 1.5B | b11 | 0 | 0 | 0 | 4 |
| 1.5B | b17 | 0 | 0 | 0 | 4 |
| 1.5B | b23 | 0 | 2 | 4 | 4 |
| 1.5B | c05 | 2 | 0 | 4 | 2 |
| 1.5B | c11 | 2 | 0 | 4 | 2 |
| 1.5B | c17 | 0 | 0 | 2 | 4 |
| 1.5B | c23 | 0 | 2 | 0 | 4 |
| 3B | a05 | 2 | 1 | 2 | 2 |
| 3B | a11 | 0 | 0 | 4 | 4 |
| 3B | a17 | 2 | 0 | 4 | 2 |
| 3B | a23 | 2 | 1 | 4 | 1 |
| 3B | b05 | 0 | 0 | 0 | 4 |
| 3B | b11 | 0 | 0 | 0 | 1 |
| 3B | b17 | 0 | 0 | 0 | 0 |
| 3B | b23 | 0 | 0 | 4 | 4 |
| 3B | c05 | 0 | 0 | 3 | 4 |
| 3B | c11 | 2 | 0 | 4 | 0 |
| 3B | c17 | 0 | 0 | 2 | 4 |
| 3B | c23 | 4 | 0 | 4 | 0 |
