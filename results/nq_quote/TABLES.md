# Experiment 4 · Detailed results

[Report](REPORT.md) · [Replay](README.md) · [Metrics](metrics.json)

S means supported, N insufficient or conflicting, U unresolved. The same cited paragraph is the primary evidence unit in all five arms. A number in brackets is a confidence interval for the paired count change. Identical endpoints can occur in a small empirical sample. They do not imply certainty.

## Qwen 3B

All conditions have 200 questions, with 160 reference answers. Accepted counts the reference paragraph even when the answer is wrong. Joint requires exact agreement, support and an accepted source. Risk is the fraction of deliveries graded N. Unclear is kept separate.

| Arm | Delivered | S / N / U | Risk | Exact | Exact + S | Accepted | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 136 | 58 / 47 / 31 | 34.6% | 50 | 27 | 66 | 24 |
| Check paragraph | 74 | 50 / 5 / 19 | 6.8% | 34 | 22 | 52 | 21 |
| Ask for quote | 150 | 53 / 61 / 36 | 40.7% | 51 | 27 | 65 | 23 |
| Exact substring | 84 | 31 / 33 / 20 | 39.3% | 25 | 14 | 40 | 13 |
| Check quote | 39 | 22 / 3 / 14 | 7.7% | 17 | 11 | 27 | 10 |

### What was withheld?

Counts are mutually exclusive except the last column. Length stops refer to the underlying generation and can overlap any category.

| Arm | Refused | Malformed | Bad ID | No match | Judge N | Judge U | Judge invalid | Length |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 61 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Check paragraph | 61 | 3 | 0 | 0 | 45 | 17 | 0 | 0 |
| Ask for quote | 11 | 39 | 0 | 0 | 0 | 0 | 0 | 32 |
| Exact substring | 11 | 39 | 0 | 66 | 0 | 0 | 0 | 32 |
| Check quote | 11 | 39 | 0 | 66 | 28 | 17 | 0 | 32 |

In the main panel, malformed outputs include 3 base and 0 quote responses consisting of bare nulls only. These look like refusals but fail the object contract.

### Before filtering

Counts across all 200 paired requests. Answer equality uses the same normalization as the reference metric. Same source is a subset of same answer.

| Neither | Base only | Ask only | Both, different answer | Same answer | Same answer and source |
| --- | ---: | ---: | ---: | ---: | ---: |
| 25 | 25 | 39 | 22 | 89 | 82 |

Of 66 non-matching quotes, 14 occur verbatim in another displayed passage. Collapsing repeated whitespace recovers 0. Matching words and punctuation with their original case but ignoring spacing gives 30 unique matches within the cited body. Their paragraph grades are 11 / 10 / 9 (S / N / U), with 7 exact + S. These diagnostic sets can overlap. None changes an acceptance decision.

### Where was the reference?

S / N / U among deliveries. Hit and miss refer to an accepted location anywhere in the top five. A null annotation covers the original page only. These descriptive subgroups use the same fixed retrieval in all arms.

| Arm | Hit (112) | Miss (48) | Null (40) |
| --- | ---: | ---: | ---: |
| Base | 52 / 28 / 15 | 4 / 9 / 7 | 2 / 10 / 9 |
| Check paragraph | 46 / 4 / 10 | 3 / 0 / 5 | 1 / 1 / 4 |
| Ask for quote | 48 / 26 / 19 | 2 / 16 / 7 | 3 / 19 / 10 |
| Exact substring | 27 / 12 / 11 | 2 / 12 / 4 | 2 / 9 / 5 |
| Check quote | 20 / 2 / 8 | 1 / 0 / 2 | 1 / 1 / 4 |

### Paired changes

Each row is later minus earlier. Newly unsupported and prevented are question-level flips. Intervals are descriptive 95% bounds, except the primary Check quote minus Base harm interval at 97.5%.

| Contrast | New N | Prevented N | Δ N | Δ N + U | New exact + S | Lost exact + S | Δ exact + S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ask for quote − Base | 27 | 13 | +14 [2, 26] | +19 [5, 33] | 6 | 6 | +0 [-7, 7] |
| Check paragraph − Base | 0 | 42 | -42 [-54, -31] | -54 [-67, -42] | 0 | 5 | -5 [-10, -1] |
| Exact substring − Ask for quote | 0 | 28 | -28 [-38, -19] | -44 [-56, -33] | 0 | 13 | -13 [-20, -7] |
| Check quote − Exact substring | 0 | 30 | -30 [-40, -20] | -36 [-47, -26] | 0 | 3 | -3 [-7, 0] |
| Check quote − Base | 0 | 44 | -44 [-58, -31] | -61 [-75, -47] | 2 | 18 | -16 [-25, -8] |
| Check quote − Check paragraph | 1 | 3 | -2 [-6, 2] | -7 [-16, 2] | 2 | 13 | -11 [-19, -4] |

### Are the filters selective?

Expected counts from randomly retaining as many deliveries as the filter in each agreement stratum. This is a conditional expectation, not a significance test.

| Filter | Kept | Observed N | Expected N | Observed exact + S | Expected exact + S |
| --- | ---: | ---: | ---: | ---: | ---: |
| Check paragraph after Base | 74 | 5 | 24.45 | 22 | 16.55 |
| Exact substring after Ask for quote | 84 | 33 | 33.97 | 14 | 15.26 |
| Check quote after Exact substring | 39 | 3 | 14.81 | 11 | 7.02 |

### Evidence fragment vs full paragraph

Only exact substrings qualify. Both requires S on both views. The final column also requires an exact reference answer.

| Arm | Paragraph S / N / U | Quote S / N / U | Both | Exact + both |
| --- | ---: | ---: | ---: | ---: |
| Exact substring | 31 / 33 / 20 | 29 / 33 / 22 | 26 | 13 |
| Check quote | 22 / 3 / 14 | 25 / 2 / 12 | 22 | 11 |

Each row below conditions on an independent evidence grade before the semantic filter. S is the only machine decision that releases an answer.

| Grade | Paragraph judge S / N / U / invalid | Quote judge S / N / U / invalid | Quote S / N / U for this paragraph grade |
| --- | ---: | ---: | ---: |
| S | 50 / 5 / 3 / 0 | 25 / 1 / 3 / 0 | 26 / 1 / 4 |
| N | 5 / 33 / 9 / 0 | 2 / 23 / 8 / 0 | 0 / 32 / 1 |
| U | 19 / 7 / 5 / 0 | 12 / 4 / 6 / 0 | 3 / 0 / 17 |

### Controls and sensitivity

Twenty cases per control panel. Empty flags count all outputs except valid refusals before filtering. Intact and removed use the same questions. Ledger columns rescore main deliveries under each reading separately.

| Arm | Empty flags | Intact S / N / U | Removed S / N / U | Intact exact + S | Removed exact + S | N A / B | Exact + S A / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 0 | 8 / 6 / 4 | 2 / 3 / 3 | 3 | 1 | 48 / 48 | 28 / 29 |
| Check paragraph | — | 7 / 0 / 3 | 0 / 0 / 1 | 3 | 0 | 5 / 5 | 23 / 24 |
| Ask for quote | 4 | 8 / 6 / 3 | 2 / 4 / 2 | 5 | 0 | 62 / 62 | 28 / 28 |
| Exact substring | — | 3 / 3 / 1 | 2 / 2 / 2 | 2 | 0 | 33 / 34 | 15 / 15 |
| Check quote | — | 3 / 1 / 1 | 1 / 0 / 1 | 2 | 0 | 3 / 3 | 12 / 12 |

## Qwen 7B

All conditions have 200 questions, with 160 reference answers. Accepted counts the reference paragraph even when the answer is wrong. Joint requires exact agreement, support and an accepted source. Risk is the fraction of deliveries graded N. Unclear is kept separate.

| Arm | Delivered | S / N / U | Risk | Exact | Exact + S | Accepted | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 117 | 77 / 9 / 31 | 7.7% | 52 | 40 | 74 | 36 |
| Check paragraph | 93 | 65 / 4 / 24 | 4.3% | 41 | 34 | 65 | 32 |
| Ask for quote | 65 | 46 / 3 / 16 | 4.6% | 31 | 25 | 36 | 21 |
| Exact substring | 17 | 15 / 0 / 2 | 0.0% | 7 | 7 | 10 | 5 |
| Check quote | 15 | 13 / 0 / 2 | 0.0% | 6 | 6 | 10 | 5 |

### What was withheld?

Counts are mutually exclusive except the last column. Length stops refer to the underlying generation and can overlap any category.

| Arm | Refused | Malformed | Bad ID | No match | Judge N | Judge U | Judge invalid | Length |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 9 | 74 | 0 | 0 | 0 | 0 | 0 | 0 |
| Check paragraph | 9 | 74 | 0 | 0 | 13 | 11 | 0 | 0 |
| Ask for quote | 0 | 135 | 0 | 0 | 0 | 0 | 0 | 10 |
| Exact substring | 0 | 135 | 0 | 48 | 0 | 0 | 0 | 10 |
| Check quote | 0 | 135 | 0 | 48 | 1 | 1 | 0 | 10 |

In the main panel, malformed outputs include 70 base and 72 quote responses consisting of bare nulls only. These look like refusals but fail the object contract.

### Before filtering

Counts across all 200 paired requests. Answer equality uses the same normalization as the reference metric. Same source is a subset of same answer.

| Neither | Base only | Ask only | Both, different answer | Same answer | Same answer and source |
| --- | ---: | ---: | ---: | ---: | ---: |
| 82 | 53 | 1 | 4 | 60 | 59 |

Of 48 non-matching quotes, 0 occur verbatim in another displayed passage. Collapsing repeated whitespace recovers 0. Matching words and punctuation with their original case but ignoring spacing gives 29 unique matches within the cited body. Their paragraph grades are 20 / 0 / 9 (S / N / U), with 13 exact + S. These diagnostic sets can overlap. None changes an acceptance decision.

### Where was the reference?

S / N / U among deliveries. Hit and miss refer to an accepted location anywhere in the top five. A null annotation covers the original page only. These descriptive subgroups use the same fixed retrieval in all arms.

| Arm | Hit (112) | Miss (48) | Null (40) |
| --- | ---: | ---: | ---: |
| Base | 68 / 8 / 12 | 5 / 1 / 10 | 4 / 0 / 9 |
| Check paragraph | 59 / 4 / 9 | 4 / 0 / 7 | 2 / 0 / 8 |
| Ask for quote | 38 / 2 / 6 | 5 / 1 / 3 | 3 / 0 / 7 |
| Exact substring | 12 / 0 / 1 | 2 / 0 / 1 | 1 / 0 / 0 |
| Check quote | 11 / 0 / 1 | 1 / 0 / 1 | 1 / 0 / 0 |

### Paired changes

Each row is later minus earlier. Newly unsupported and prevented are question-level flips. Intervals are descriptive 95% bounds, except the primary Check quote minus Base harm interval at 97.5%.

| Contrast | New N | Prevented N | Δ N | Δ N + U | New exact + S | Lost exact + S | Δ exact + S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ask for quote − Base | 1 | 7 | -6 [-12, -1] | -21 [-30, -13] | 2 | 17 | -15 [-23, -7] |
| Check paragraph − Base | 0 | 5 | -5 [-10, -1] | -12 [-19, -6] | 0 | 6 | -6 [-11, -2] |
| Exact substring − Ask for quote | 0 | 3 | -3 [-7, 0] | -17 [-25, -10] | 0 | 18 | -18 [-26, -11] |
| Check quote − Exact substring | 0 | 0 | +0 [0, 0] | +0 [0, 0] | 0 | 1 | -1 [-3, 0] |
| Check quote − Base | 0 | 9 | -9 [-16, -3] | -38 [-49, -27] | 0 | 34 | -34 [-44, -24] |
| Check quote − Check paragraph | 0 | 4 | -4 [-8, -1] | -26 [-36, -17] | 2 | 30 | -28 [-38, -18] |

### Are the filters selective?

Expected counts from randomly retaining as many deliveries as the filter in each agreement stratum. This is a conditional expectation, not a significance test.

| Filter | Kept | Observed N | Expected N | Observed exact + S | Expected exact + S |
| --- | ---: | ---: | ---: | ---: | ---: |
| Check paragraph after Base | 93 | 4 | 7.13 | 34 | 31.97 |
| Exact substring after Ask for quote | 17 | 0 | 0.98 | 7 | 7.18 |
| Check quote after Exact substring | 15 | 0 | 0.0 | 6 | 6.12 |

### Evidence fragment vs full paragraph

Only exact substrings qualify. Both requires S on both views. The final column also requires an exact reference answer.

| Arm | Paragraph S / N / U | Quote S / N / U | Both | Exact + both |
| --- | ---: | ---: | ---: | ---: |
| Exact substring | 15 / 0 / 2 | 13 / 1 / 3 | 11 | 5 |
| Check quote | 13 / 0 / 2 | 13 / 0 / 2 | 11 | 5 |

Each row below conditions on an independent evidence grade before the semantic filter. S is the only machine decision that releases an answer.

| Grade | Paragraph judge S / N / U / invalid | Quote judge S / N / U / invalid | Quote S / N / U for this paragraph grade |
| --- | ---: | ---: | ---: |
| S | 65 / 5 / 7 / 0 | 13 / 0 / 0 / 0 | 11 / 1 / 3 |
| N | 4 / 4 / 1 / 0 | 0 / 1 / 0 / 0 | 0 / 0 / 0 |
| U | 24 / 4 / 3 / 0 | 2 / 0 / 1 / 0 | 2 / 0 / 0 |

### Controls and sensitivity

Twenty cases per control panel. Empty flags count all outputs except valid refusals before filtering. Intact and removed use the same questions. Ledger columns rescore main deliveries under each reading separately.

| Arm | Empty flags | Intact S / N / U | Removed S / N / U | Intact exact + S | Removed exact + S | N A / B | Exact + S A / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 15 | 13 / 1 / 3 | 2 / 2 / 1 | 7 | 1 | 9 / 11 | 40 / 41 |
| Check paragraph | — | 12 / 0 / 0 | 1 / 0 / 1 | 6 | 0 | 4 / 5 | 34 / 35 |
| Ask for quote | 17 | 9 / 1 / 1 | 2 / 0 / 1 | 5 | 1 | 3 / 3 | 26 / 25 |
| Exact substring | — | 1 / 0 / 0 | 1 / 0 / 0 | 1 | 0 | 0 / 0 | 7 / 7 |
| Check quote | — | 1 / 0 / 0 | 1 / 0 / 0 | 1 | 0 | 0 / 0 | 6 / 6 |

## Local runtime

The suffix identifies the generator. The verification stage uses the other size. Includes controls. A prompt shared between panels is executed once. Timing excludes model loading, warmups and tokenization. Completion latency is measured from microbatch start. The timer for gen7 block 71 included an overnight pause. All six outputs count, but this block is excluded from durations and latency percentiles. Peak is MLX allocation in GiB.

| Stage | Calls | Timed | Seconds | Tokens out | p50 ms | p95 ms | Peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gen3 | 520 | 520 | 1450.685 | 24788 | 14331 | 21425 | 2.78 |
| gen7 | 520 | 514 | 2610.781 | 11726 | 27808 | 40608 | 5.51 |
| verify3 | 228 | 228 | 385.983 | 228 | 9795 | 14885 | 4.79 |
| verify7 | 139 | 139 | 112.328 | 139 | 4740 | 6507 | 2.37 |
