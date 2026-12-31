# Experiment 5 · Detailed results

[Report](REPORT.md) · [Replay](README.md) · [Raw counts](metrics.json)

Each reader has 200 questions, 160 with a reference. S means supported, N means insufficient or contradictory evidence and U means unresolved. The unfiltered arm displays the cited paragraph. All support grades come from blind readings, separate from the verifier's release decision.

## Qwen2.5 3B

136/136 valid sentence IDs, 14 single-sentence paragraphs. Among 122 multi-sentence proposals, 52 selected sentence one. Position is descriptive. Lead sentences can contain more relevant information.

### What would be delivered?

The primary grade uses the full cited paragraph even for short evidence. Risk measures N among deliveries. Accepted identifies a reference location. Joint requires the accepted location, exact reference answer and support.

| Arm | Delivered | Full S / N / U | Risk | Exact | Exact + S | Accepted | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 136 | 58 / 47 / 31 | 34.6% | 50 | 27 | 66 | 24 |
| One sentence | 72 | 47 / 6 / 19 | 8.3% | 30 | 21 | 47 | 18 |
| With neighbors | 72 | 48 / 5 / 19 | 6.9% | 31 | 20 | 48 | 19 |
| Paragraph | 74 | 50 / 5 / 19 | 6.8% | 34 | 22 | 52 | 21 |

### Does the displayed evidence suffice?

Before covers all eligible proposals. Machine S / N / U / invalid shows verifier decisions. The other S / N / U columns show independent evidence grades. Both requires support from the displayed text and whole source. Exact + both also requires agreement with the short reference.

| Arm | Before S / N / U | Machine | Delivered S / N / U | Both | Exact + both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 58 / 47 / 31 | — | 58 / 47 / 31 | 58 | 27 |
| One sentence | 53 / 53 / 30 | 72 / 49 / 15 / 0 | 49 / 5 / 18 | 44 | 20 |
| With neighbors | 56 / 51 / 29 | 72 / 47 / 17 / 0 | 50 / 5 / 17 | 48 | 20 |
| Paragraph | 58 / 47 / 31 | 74 / 45 / 17 / 0 | 50 / 5 / 19 | 50 | 22 |

### Paired changes

Later minus earlier on the full panel. The two primary With neighbors minus One sentence endpoints (N and exact + S) use 98.75% intervals across two pipelines. All others use descriptive 95% intervals. Gains and losses count individual flips, which can offset one another.

| Contrast | Δ delivered | New / prevented N | Δ N | Δ N + U | Gained / lost exact + S | Δ exact + S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One sentence − Unfiltered | -64 [-77, -51] | 0 / 41 | -41 [-52, -30] | -53 [-65, -41] | 0 / 6 | -6 [-11, -2] |
| With neighbors − Unfiltered | -64 [-77, -51] | 0 / 42 | -42 [-54, -31] | -54 [-66, -42] | 0 / 7 | -7 [-12, -2] |
| Paragraph − Unfiltered | -62 [-75, -49] | 0 / 42 | -42 [-54, -31] | -54 [-67, -42] | 0 / 5 | -5 [-10, -1] |
| With neighbors − One sentence | +0 [-7, 7] | 1 / 2 | -1 [-6, 3] | -1 [-6, 4] | 2 / 3 | -1 [-7, 4] |
| With neighbors − Paragraph | -2 [-7, 3] | 0 / 0 | +0 [0, 0] | +0 [-3, 3] | 0 / 2 | -2 [-5, 0] |
| One sentence − Paragraph | -2 [-10, 6] | 2 / 1 | +1 [-2, 4] | +1 [-5, 7] | 2 / 3 | -1 [-5, 3] |

### When the text actually changes

The last five columns are restricted to cases where offsets changed. Shown S counts sufficient evidence before filtering. The remaining counts use the full paragraph grade after filtering. Arrows show earlier to later.

| Longer vs shorter | Identical | Changed | Shown S | Delivered | N | Exact + S | Admitted / withheld |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| With neighbors vs One sentence | 14 | 122 | 48 → 51 | 66 → 66 | 5 → 4 | 18 → 17 | 7 / 7 |
| Paragraph vs With neighbors | 53 | 83 | 35 → 37 | 42 → 44 | 1 → 1 | 13 → 15 | 4 / 2 |
| Paragraph vs One sentence | 14 | 122 | 48 → 53 | 66 → 68 | 5 → 4 | 18 → 19 | 10 / 8 |

### Does keeping fewer answers explain the result?

Expected counts if the unfiltered pool were randomly reduced to each filter's volume within each annotation group. The screen requires a negative upper 95% bound for Δ N, at least 90% exact + S by count and no empty delivery. It is descriptive, independent of the primary comparison.

| Arm | Kept | N | Random N | Exact + S | Random exact + S | Screen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One sentence | 72 | 6 | 24.14 | 21 | 15.48 | Fail |
| With neighbors | 72 | 5 | 24.01 | 20 | 15.76 | Fail |
| Paragraph | 74 | 5 | 24.45 | 22 | 16.55 | Fail |

The next diagnostic reduces every arm to the smallest observed volume in each stratum. Entries are expected counts under uniform random retention. They do not describe an operating threshold or a significance test.

| Arm | Common volume | N | U | Exact + S |
| --- | ---: | ---: | ---: | ---: |
| Unfiltered | 69 | 22.91 | 14.39 | 15.23 |
| One sentence | 69 | 5.52 | 17.64 | 20.5 |
| With neighbors | 69 | 4.75 | 17.85 | 19.35 |
| Paragraph | 69 | 4.74 | 17.88 | 20.28 |

### Controls

Twenty questions per panel. Intact and removed are matched. All accepted passages were removed in the latter, with remaining source IDs unchanged. Empty controls inherit the absence of a valid source from experiment 4.

| Arm | Empty delivered | Intact S / N / U | Removed S / N / U | Intact exact + S | Removed exact + S |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 0 | 8 / 6 / 4 | 2 / 3 / 3 | 3 | 1 |
| One sentence | 0 | 8 / 0 / 2 | 0 / 0 / 2 | 3 | 0 |
| With neighbors | 0 | 8 / 0 / 3 | 0 / 0 / 1 | 3 | 0 |
| Paragraph | 0 | 7 / 0 / 3 | 0 / 0 / 1 | 3 | 0 |

## Qwen2.5 7B

116/117 valid sentence IDs, 7 single-sentence paragraphs. Among 110 multi-sentence proposals, 44 selected sentence one. Position is descriptive. Lead sentences can contain more relevant information.

### What would be delivered?

The primary grade uses the full cited paragraph even for short evidence. Risk measures N among deliveries. Accepted identifies a reference location. Joint requires the accepted location, exact reference answer and support.

| Arm | Delivered | Full S / N / U | Risk | Exact | Exact + S | Accepted | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 117 | 77 / 9 / 31 | 7.7% | 52 | 40 | 74 | 36 |
| One sentence | 88 | 60 / 5 / 23 | 5.7% | 39 | 32 | 57 | 28 |
| With neighbors | 87 | 61 / 5 / 21 | 5.7% | 40 | 33 | 60 | 31 |
| Paragraph | 93 | 65 / 4 / 24 | 4.3% | 41 | 34 | 65 | 32 |

### Does the displayed evidence suffice?

Before covers all eligible proposals. Machine S / N / U / invalid shows verifier decisions. The other S / N / U columns show independent evidence grades. Both requires support from the displayed text and whole source. Exact + both also requires agreement with the short reference.

| Arm | Before S / N / U | Machine | Delivered S / N / U | Both | Exact + both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 77 / 9 / 31 | — | 77 / 9 / 31 | 77 | 40 |
| One sentence | 72 / 11 / 33 | 88 / 15 / 13 / 0 | 59 / 6 / 23 | 51 | 28 |
| With neighbors | 80 / 11 / 25 | 87 / 15 / 14 / 0 | 66 / 6 / 15 | 61 | 33 |
| Paragraph | 77 / 9 / 31 | 93 / 13 / 11 / 0 | 65 / 4 / 24 | 65 | 34 |

### Paired changes

Later minus earlier on the full panel. The two primary With neighbors minus One sentence endpoints (N and exact + S) use 98.75% intervals across two pipelines. All others use descriptive 95% intervals. Gains and losses count individual flips, which can offset one another.

| Contrast | Δ delivered | New / prevented N | Δ N | Δ N + U | Gained / lost exact + S | Δ exact + S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One sentence − Unfiltered | -29 [-39, -20] | 0 / 4 | -4 [-8, -1] | -12 [-19, -6] | 0 / 8 | -8 [-14, -3] |
| With neighbors − Unfiltered | -30 [-40, -20] | 0 / 4 | -4 [-8, -1] | -14 [-22, -7] | 0 / 7 | -7 [-12, -2] |
| Paragraph − Unfiltered | -24 [-33, -16] | 0 / 5 | -5 [-10, -1] | -12 [-19, -6] | 0 / 6 | -6 [-11, -2] |
| With neighbors − One sentence | -1 [-9, 8] | 0 / 0 | +0 [0, 0] | -2 [-6, 2] | 5 / 4 | +1 [-6, 9] |
| With neighbors − Paragraph | -6 [-13, 1] | 1 / 0 | +1 [0, 3] | -2 [-7, 3] | 2 / 3 | -1 [-5, 3] |
| One sentence − Paragraph | -5 [-15, 5] | 1 / 0 | +1 [0, 3] | +0 [-5, 5] | 5 / 7 | -2 [-9, 5] |

### When the text actually changes

The last five columns are restricted to cases where offsets changed. Shown S counts sufficient evidence before filtering. The remaining counts use the full paragraph grade after filtering. Arrows show earlier to later.

| Longer vs shorter | Identical | Changed | Shown S | Delivered | N | Exact + S | Admitted / withheld |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| With neighbors vs One sentence | 7 | 109 | 66 → 74 | 83 → 82 | 5 → 5 | 29 → 30 | 9 / 10 |
| Paragraph vs With neighbors | 45 | 71 | 49 → 46 | 52 → 58 | 1 → 0 | 18 → 19 | 10 / 4 |
| Paragraph vs One sentence | 7 | 109 | 66 → 71 | 83 → 88 | 5 → 4 | 29 → 31 | 15 / 10 |

### Does keeping fewer answers explain the result?

Expected counts if the unfiltered pool were randomly reduced to each filter's volume within each annotation group. The screen requires a negative upper 95% bound for Δ N, at least 90% exact + S by count and no empty delivery. It is descriptive, independent of the primary comparison.

| Arm | Kept | N | Random N | Exact + S | Random exact + S | Screen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One sentence | 88 | 5 | 6.7 | 32 | 29.59 | Fail |
| With neighbors | 87 | 5 | 6.7 | 33 | 29.59 | Fail |
| Paragraph | 93 | 4 | 7.13 | 34 | 31.97 | Fail |

The next diagnostic reduces every arm to the smallest observed volume in each stratum. Entries are expected counts under uniform random retention. They do not describe an operating threshold or a significance test.

| Arm | Common volume | N | U | Exact + S |
| --- | ---: | ---: | ---: | ---: |
| Unfiltered | 87 | 6.7 | 23.23 | 29.59 |
| One sentence | 87 | 5.0 | 22.18 | 32.0 |
| With neighbors | 87 | 5.0 | 21.0 | 33.0 |
| Paragraph | 87 | 3.73 | 22.93 | 31.4 |

### Controls

Twenty questions per panel. Intact and removed are matched. All accepted passages were removed in the latter, with remaining source IDs unchanged. Empty controls inherit the absence of a valid source from experiment 4.

| Arm | Empty delivered | Intact S / N / U | Removed S / N / U | Intact exact + S | Removed exact + S |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 0 | 13 / 1 / 3 | 2 / 2 / 1 | 7 | 1 |
| One sentence | 0 | 12 / 0 / 2 | 2 / 0 / 1 | 7 | 1 |
| With neighbors | 0 | 13 / 0 / 1 | 2 / 0 / 1 | 7 | 1 |
| Paragraph | 0 | 12 / 0 / 0 | 1 / 0 / 1 | 6 | 0 |
