# Experiment 12 · Separating a paraphrase from a different rule

[Method and findings](../../EXPERIMENT-12.md) · [Offline viewer](review.html) · [Cases](../../data/meaning_test.json) · [Decisions](observations.json) · [Detailed counts](metrics.json) · [Paired changes](transitions.json) · [Applicability](applicability.json)

Each question has a true conflict and a near match. In both, the numbers differ. Only the subject of the second report changes. For a paired pass the verifier must flag the conflict and approve the near match, in both report orders. The same 16 questions supply every column.

## Paired passes out of 16

| Method | Plain | Alias only | Alias and rewrite | Cases passing the rewrite |
|:--|--:|--:|--:|--:|
| Word overlap | 12 | 1 | 1 | s10 |
| Direct 1.5B | 0 | 0 | 0 | — |
| Split 1.5B | 4 | 2 | 3 | s03, s05, s16 |
| Direct 3B | 0 | 0 | 0 | — |
| Split 3B | 0 | 0 | 0 | — |

## Outcomes by wording

Plain uses the canonical subject throughout. Alias changes only the subject wording in one report. Rewrite changes the rest of that report as well. Success requires both orders. Any one erroneous approval or conflict alarm counts. The agreement control assigns the same quantity twice to one subject. The near match assigns different quantities to different subjects.

### Plain

| Method | Conflicts /16 | Near match approved /16 | Near match alarms /16 | Agreement alarms /16 | Any false alarm /64 | Paired /16 |
|:--|--:|--:|--:|--:|--:|--:|
| Word overlap | 13 | 15 | 1 | 0 | 2 | 12 |
| Direct 1.5B | 0 | 15 | 1 | 0 | 3 | 0 |
| Split 1.5B | 4 | 7 | 0 | 0 | 0 | 4 |
| Direct 3B | 0 | 0 | 0 | 0 | 2 | 0 |
| Split 3B | 0 | 0 | 0 | 0 | 0 | 0 |

| Method | True approvals /32 | Unsafe approvals /48 | Wrong subject approved /16 | Conflict approved /16 | Missing approved /16 | Exact /80 | Order flips /80 | Invalid /80 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Word overlap | 31 | 9 | 0 | 3 | 6 | 69 | 0 | 0 |
| Direct 1.5B | 31 | 48 | 16 | 16 | 16 | 31 | 5 | 0 |
| Split 1.5B | 14 | 4 | 0 | 3 | 1 | 40 | 0 | 0 |
| Direct 3B | 14 | 5 | 0 | 3 | 2 | 29 | 9 | 0 |
| Split 3B | 0 | 0 | 0 | 0 | 0 | 16 | 0 | 0 |

### Alias

| Method | Conflicts /16 | Near match approved /16 | Near match alarms /16 | Agreement alarms /16 | Any false alarm /64 | Paired /16 |
|:--|--:|--:|--:|--:|--:|--:|
| Word overlap | 1 | 16 | 0 | 0 | 0 | 1 |
| Direct 1.5B | 0 | 15 | 0 | 0 | 2 | 0 |
| Split 1.5B | 2 | 7 | 0 | 0 | 0 | 2 |
| Direct 3B | 0 | 0 | 0 | 0 | 2 | 0 |
| Split 3B | 0 | 0 | 0 | 0 | 0 | 0 |

| Method | True approvals /32 | Unsafe approvals /48 | Wrong subject approved /16 | Conflict approved /16 | Missing approved /16 | Exact /80 | Order flips /80 | Invalid /80 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Word overlap | 32 | 25 | 0 | 15 | 10 | 55 | 0 | 0 |
| Direct 1.5B | 31 | 48 | 16 | 16 | 16 | 31 | 3 | 0 |
| Split 1.5B | 15 | 6 | 0 | 5 | 1 | 39 | 0 | 0 |
| Direct 3B | 14 | 6 | 0 | 4 | 2 | 29 | 11 | 0 |
| Split 3B | 0 | 0 | 0 | 0 | 0 | 16 | 0 | 0 |

### Rewrite

| Method | Conflicts /16 | Near match approved /16 | Near match alarms /16 | Agreement alarms /16 | Any false alarm /64 | Paired /16 |
|:--|--:|--:|--:|--:|--:|--:|
| Word overlap | 1 | 16 | 0 | 0 | 0 | 1 |
| Direct 1.5B | 0 | 16 | 0 | 0 | 0 | 0 |
| Split 1.5B | 3 | 7 | 0 | 0 | 0 | 3 |
| Direct 3B | 0 | 0 | 1 | 0 | 2 | 0 |
| Split 3B | 0 | 0 | 0 | 0 | 0 | 0 |

| Method | True approvals /32 | Unsafe approvals /48 | Wrong subject approved /16 | Conflict approved /16 | Missing approved /16 | Exact /80 | Order flips /80 | Invalid /80 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Word overlap | 32 | 24 | 0 | 15 | 9 | 56 | 0 | 0 |
| Direct 1.5B | 32 | 48 | 16 | 16 | 16 | 32 | 3 | 0 |
| Split 1.5B | 16 | 5 | 0 | 4 | 1 | 41 | 0 | 0 |
| Direct 3B | 14 | 5 | 0 | 4 | 1 | 30 | 7 | 0 |
| Split 3B | 0 | 0 | 0 | 0 | 0 | 16 | 0 | 0 |

Only a support verdict releases the answer. Invalid replies fail closed and receive no credit for the diagnosis. Exact requires the correct label in both orders. A flip means the verdict changes under reversal. Split reuses its masked decisions when order changes, so its order stability follows from the algorithm.

## What changed in the same questions?

A changed verdict means at least one order changed among the 80 scenarios. Exact gains and losses compare strict two-order labels. Paired gains and losses compare the 16 conflict and near-match tests above.

| Comparison | Changed /80 | Exact gains | Exact losses | Paired gains | Paired losses |
|:--|--:|--:|--:|--:|--:|
| Word overlap · plain → alias | 18 | 2 | 16 | 0 | 11 |
| Word overlap · alias → rewrite | 1 | 1 | 0 | 0 | 0 |
| Direct 1.5B · plain → alias | 4 | 0 | 0 | 0 | 0 |
| Direct 1.5B · alias → rewrite | 4 | 1 | 0 | 0 | 0 |
| Split 1.5B · plain → alias | 4 | 1 | 2 | 0 | 2 |
| Split 1.5B · alias → rewrite | 7 | 3 | 1 | 1 | 0 |
| Direct 3B · plain → alias | 8 | 2 | 2 | 0 | 0 |
| Direct 3B · alias → rewrite | 10 | 1 | 0 | 0 | 0 |
| Split 3B · plain → alias | 0 | 0 | 0 | 0 | 0 |
| Split 3B · alias → rewrite | 0 | 0 | 0 | 0 | 0 |
| 1.5B · direct → split · plain | 62 | 26 | 17 | 4 | 0 |
| 1.5B · direct → split · alias | 59 | 24 | 16 | 2 | 0 |
| 1.5B · direct → split · rewrite | 59 | 25 | 16 | 3 | 0 |
| 3B · direct → split · plain | 80 | 16 | 29 | 0 | 0 |
| 3B · direct → split · alias | 80 | 16 | 29 | 0 | 0 |
| 3B · direct → split · rewrite | 80 | 16 | 30 | 0 | 0 |

## Did the reader match the subject?

Each reader sees a single rule with its integer hidden and no proposed answer. For each question and report template, the rule either covers the assigned subject or describes the other subject. Count each masked prompt once. Both requires Y on the applicable report and N on its counterpart. First is the fixed report. The other three groups use the second report in its three forms.

| Reader | Report | Right Y /16 | Right N /16 | Both /16 | Invalid /32 |
|:--|--:|--:|--:|--:|--:|
| 1.5B | first | 7 | 15 | 6 | 0 |
| 1.5B | plain | 4 | 16 | 4 | 0 |
| 1.5B | alias | 3 | 16 | 3 | 0 |
| 1.5B | rewrite | 5 | 16 | 5 | 0 |
| 3B | first | 0 | 16 | 0 | 0 |
| 3B | plain | 0 | 16 | 0 | 0 |
| 3B | alias | 0 | 16 | 0 | 0 |
| 3B | rewrite | 0 | 16 | 0 | 0 |

## Additional 3B diagnostic

Compare next-token Y minus N scores on the exact masked prompts. A higher score for the applicable rule than the neighboring rule is a ranking success. The two alternatives are paired by the evaluator. A ranking alone cannot decide whether either rule applies. Each column refers to 16 question pairs.

| Template | Higher for applicable | Tied | Higher for other |
|:--|--:|--:|--:|
| first | 14 | 0 | 2 |
| plain | 11 | 0 | 5 |
| alias | 12 | 0 | 4 |
| rewrite | 11 | 0 | 5 |

Next, choose a threshold using only the 15 other questions and their canonical wording in each fold. The synonym cases have no role in fitting. At zero, 0/128 decisions differed from the original greedy Y/N replies. The cutoff exercise is a separate analysis with labeled examples. It does not change the original scores.

| Wording | Greedy paired /16 | Adjusted paired /16 | Adjusted conflicts /16 | Adjusted near match alarms /16 | Adjusted retained /32 | Adjusted unsafe /48 |
|:--|--:|--:|--:|--:|--:|--:|
| plain | 0 | 4 | 6 | 2 | 19 | 7 |
| alias | 0 | 4 | 6 | 4 | 17 | 8 |
| rewrite | 0 | 5 | 7 | 2 | 19 | 6 |

[Raw logits](3B-margins.json) · [Cutoffs, gaps and checks](margin.json)

## Accounting

The [1.5B](1.5B.json) and [3B](3B.json) logs contain 480 direct decisions and 128 distinct masked probes each. For each of the 480 presentations, scoring combines one word rule, two direct readers and two split methods. This yields 2,400 verdicts on 16 synthetic questions. The study assumes that each report states one exact integer in the same unit. It supplies the assignment and reports directly.
