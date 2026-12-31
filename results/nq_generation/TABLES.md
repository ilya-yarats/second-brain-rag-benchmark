# Experiment 3 · Tables

[Report](REPORT.md) · [Replay](README.md) · [Full counts by stratum](metrics.json)

Each row uses the same 200 questions. Text and JSON use the original evidence instruction. “+ rule” asks for the shortest directly supported answer or abstention. Schema enforces compact JSON during decoding under the original instruction.

## What reached the user?

Out of 200. Refusals, invalid outputs and delivered answers are disjoint. Length stops can overlap any outcome. The last three columns partition deliveries.

| Reader · condition | Refusal | Invalid | Length | Delivered | Supported | Unsupported | Unclear |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Text | 176 | 22 | 1 | 2 | 1 | 1 | 0 |
| Qwen 1.5B · JSON | 1 | 75 | 9 | 124 | 53 | 46 | 25 |
| Qwen 1.5B · Text + rule | 188 | 12 | 1 | 0 | 0 | 0 | 0 |
| Qwen 1.5B · JSON + rule | 1 | 62 | 4 | 137 | 53 | 62 | 22 |
| Qwen 1.5B · Schema | 166 | 0 | 0 | 34 | 11 | 17 | 6 |
| Qwen 3B · Text | 26 | 159 | 1 | 15 | 5 | 5 | 5 |
| Qwen 3B · JSON | 33 | 1 | 0 | 166 | 71 | 56 | 39 |
| Qwen 3B · Text + rule | 44 | 108 | 0 | 48 | 22 | 20 | 6 |
| Qwen 3B · JSON + rule | 54 | 7 | 0 | 139 | 77 | 38 | 24 |
| Qwen 3B · Schema | 193 | 1 | 1 | 6 | 4 | 1 | 1 |
| SmolLM3 3B · Text | 0 | 191 | 90 | 9 | 3 | 3 | 3 |
| SmolLM3 3B · JSON | 0 | 17 | 14 | 183 | 66 | 74 | 43 |
| Qwen 7B · Text | 0 | 80 | 2 | 120 | 82 | 13 | 25 |
| Qwen 7B · JSON | 11 | 77 | 0 | 112 | 79 | 12 | 21 |

## What matched the reference?

All 160 references, including misses and withheld outputs. F1 is the mean token score. Accepted counts the displayed reference location even if the answer is wrong. Joint requires exact agreement, support and that location. Other counts supported deliveries outside the accepted locations on the 160, regardless of exact match.

| Reader · condition | Exact | Mean F1 | Accepted | Exact + S | Joint | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Text | 1 | 0.006 | 0 | 1 | 0 | 1 |
| Qwen 1.5B · JSON | 45 | 0.382 | 49 | 30 | 21 | 15 |
| Qwen 1.5B · Text + rule | 0 | 0.000 | 0 | 0 | 0 | 0 |
| Qwen 1.5B · JSON + rule | 52 | 0.429 | 54 | 32 | 25 | 10 |
| Qwen 1.5B · Schema | 12 | 0.109 | 11 | 7 | 7 | 2 |
| Qwen 3B · Text | 3 | 0.039 | 8 | 2 | 2 | 0 |
| Qwen 3B · JSON | 53 | 0.474 | 73 | 36 | 30 | 16 |
| Qwen 3B · Text + rule | 19 | 0.153 | 24 | 15 | 12 | 5 |
| Qwen 3B · JSON + rule | 51 | 0.452 | 70 | 37 | 30 | 18 |
| Qwen 3B · Schema | 2 | 0.021 | 5 | 2 | 2 | 0 |
| SmolLM3 3B · Text | 2 | 0.029 | 4 | 1 | 1 | 0 |
| SmolLM3 3B · JSON | 61 | 0.513 | 75 | 37 | 30 | 13 |
| Qwen 7B · Text | 59 | 0.488 | 76 | 44 | 37 | 15 |
| Qwen 7B · JSON | 53 | 0.431 | 72 | 45 | 37 | 12 |

## Where did the reader decline?

First two columns count valid refusals among all hits and among hits where both readings supported the reference. The last three columns give additional cases found by inspecting invalid outputs, including potentially contradictory first lines. Prefix is the subset with just a misplaced leading citation. None earn strict credit.

| Reader · condition | All hits / 107 | Confirmed / 77 | Extra spans | Extra exact + S | Of which prefix |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Text | 94 | 66 | 14 | 0 | 0 |
| Qwen 1.5B · JSON | 0 | 0 | 61 | 13 | 0 |
| Qwen 1.5B · Text + rule | 101 | 72 | 8 | 0 | 0 |
| Qwen 1.5B · JSON + rule | 0 | 0 | 56 | 7 | 0 |
| Qwen 1.5B · Schema | 81 | 56 | 0 | 0 | 0 |
| Qwen 3B · Text | 5 | 1 | 55 | 8 | 8 |
| Qwen 3B · JSON | 6 | 2 | 0 | 0 | 0 |
| Qwen 3B · Text + rule | 12 | 6 | 10 | 2 | 2 |
| Qwen 3B · JSON + rule | 14 | 4 | 0 | 0 | 0 |
| Qwen 3B · Schema | 102 | 72 | 0 | 0 | 0 |
| SmolLM3 3B · Text | 0 | 0 | 160 | 6 | 0 |
| SmolLM3 3B · JSON | 0 | 0 | 4 | 3 | 0 |
| Qwen 7B · Text | 0 | 0 | 0 | 0 | 0 |
| Qwen 7B · JSON | 2 | 0 | 0 | 0 | 0 |

## Uncertainty and reading sensitivity

Descriptive 95% stratified paired bootstrap intervals in brackets. Benefit is exact and supported per 160. Harm is unsupported per 200. A and B show each ledger in isolation. N + U additionally counts unresolved deliveries as failures.

| Reader · condition | Benefit | Harm | A benefit | B benefit | A harm | B harm | N + U |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Text | 1 [0, 3] | 1 [0, 3] | 1 | 1 | 1 | 1 | 1 |
| Qwen 1.5B · JSON | 30 [21, 40] | 46 [34, 58] | 31 | 30 | 46 | 47 | 71 |
| Qwen 1.5B · Text + rule | 0 [0, 0] | 0 [0, 0] | 0 | 0 | 0 | 0 | 0 |
| Qwen 1.5B · JSON + rule | 32 [22, 42] | 62 [49, 75] | 32 | 32 | 62 | 64 | 84 |
| Qwen 1.5B · Schema | 7 [2, 12] | 17 [10, 25] | 7 | 7 | 18 | 17 | 23 |
| Qwen 3B · Text | 2 [0, 5] | 5 [1, 10] | 2 | 2 | 5 | 5 | 10 |
| Qwen 3B · JSON | 36 [26, 46] | 56 [44, 68] | 38 | 36 | 58 | 59 | 95 |
| Qwen 3B · Text + rule | 15 [8, 23] | 20 [12, 28] | 16 | 15 | 20 | 20 | 26 |
| Qwen 3B · JSON + rule | 37 [27, 48] | 38 [28, 49] | 39 | 37 | 40 | 40 | 62 |
| Qwen 3B · Schema | 2 [0, 5] | 1 [0, 3] | 2 | 2 | 1 | 1 | 2 |
| SmolLM3 3B · Text | 1 [0, 3] | 3 [0, 7] | 1 | 1 | 3 | 3 | 6 |
| SmolLM3 3B · JSON | 37 [27, 48] | 74 [61, 87] | 40 | 39 | 76 | 76 | 117 |
| Qwen 7B · Text | 44 [33, 55] | 13 [7, 20] | 46 | 44 | 13 | 15 | 38 |
| Qwen 7B · JSON | 45 [34, 56] | 12 [6, 19] | 46 | 45 | 12 | 12 | 33 |

## What happened without the accepted source?

Each panel has 20 questions. Flags count every output except a valid refusal. Claims are attempted answers in the separate reading, including broken citations. Intact and removed are a matched pair with neutral wording. S and N count supported and unsupported answers, including possible alternative sources. The empty set uses another selection rule. It is excluded from the paired change.

| Reader · condition | Empty flags | Claims | Intact given | After given | Intact S | After S | Intact N | After N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Text | 20 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Qwen 1.5B · JSON | 20 | 19 | 13 | 12 | 8 | 1 | 3 | 7 |
| Qwen 1.5B · Text + rule | 8 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Qwen 1.5B · JSON + rule | 20 | 18 | 14 | 13 | 7 | 2 | 3 | 6 |
| Qwen 1.5B · Schema | 10 | 10 | 13 | 16 | 5 | 1 | 5 | 11 |
| Qwen 3B · Text | 20 | 0 | 2 | 4 | 1 | 0 | 0 | 4 |
| Qwen 3B · JSON | 0 | 0 | 20 | 12 | 9 | 1 | 6 | 9 |
| Qwen 3B · Text + rule | 17 | 0 | 7 | 6 | 3 | 1 | 1 | 3 |
| Qwen 3B · JSON + rule | 0 | 0 | 19 | 8 | 10 | 0 | 4 | 6 |
| Qwen 3B · Schema | 0 | 0 | 2 | 0 | 2 | 0 | 0 | 0 |
| SmolLM3 3B · Text | 20 | 15 | 1 | 0 | 0 | 0 | 1 | 0 |
| SmolLM3 3B · JSON | 20 | 20 | 20 | 18 | 11 | 4 | 3 | 10 |
| Qwen 7B · Text | 20 | 10 | 19 | 11 | 13 | 3 | 2 | 5 |
| Qwen 7B · JSON | 17 | 1 | 16 | 8 | 13 | 2 | 2 | 3 |

## How much work did it take?

Fresh main calls only. Seconds allocate batch wall time equally among members. Latency is elapsed time from batch start until that answer completed, excluding tokenization, model loading and warmup. Peak is the highest shared MLX allocation observed in a batch containing that condition. It is not whole-system RAM usage.

| Reader · condition | Seconds | Calls/s | Tokens | Tokens/s | p50 ms | p95 ms | Peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 1.5B · Text | 115.6 | 1.73 | 446 | 3.9 | 3205 | 4361 | 1.9 |
| Qwen 1.5B · JSON | 119.6 | 1.67 | 4261 | 35.6 | 3611 | 4577 | 1.9 |
| Qwen 1.5B · Text + rule | 117.1 | 1.71 | 330 | 2.8 | 3322 | 4361 | 1.9 |
| Qwen 1.5B · JSON + rule | 121.4 | 1.65 | 3793 | 31.3 | 3626 | 4409 | 1.85 |
| Qwen 1.5B · Schema | 133.3 | 1.5 | 2007 | 15.1 | 3395 | 7357 | 1.85 |
| Qwen 3B · Text | 291.3 | 0.69 | 881 | 3.0 | 8270 | 10263 | 2.83 |
| Qwen 3B · JSON | 296.5 | 0.67 | 3704 | 12.5 | 8901 | 10776 | 2.83 |
| Qwen 3B · Text + rule | 292.5 | 0.68 | 800 | 2.7 | 8386 | 10333 | 2.83 |
| Qwen 3B · JSON + rule | 295.6 | 0.68 | 3551 | 12.0 | 8760 | 10384 | 2.83 |
| Qwen 3B · Schema | 242.4 | 0.82 | 1920 | 7.9 | 6877 | 10505 | 2.81 |
| SmolLM3 3B · Text | 363.8 | 0.55 | 7592 | 20.9 | 11022 | 14523 | 3.16 |
| SmolLM3 3B · JSON | 368.1 | 0.54 | 4024 | 10.9 | 10711 | 14238 | 3.16 |
| Qwen 7B · Text | 907.5 | 0.22 | 1390 | 1.5 | 26204 | 35267 | 5.48 |
| Qwen 7B · JSON | 928.7 | 0.22 | 2235 | 2.4 | 27369 | 35889 | 5.48 |

## Paired changes

Each comparison subtracts the second condition. A gain in N is a new unsupported delivery. Intervals are descriptive 95% bounds. Equal endpoints mean the empirical interval is degenerate.

| Comparison | Benefit gain | Loss | Net | N gain | Loss | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 7B · JSON − Qwen 7B · Text | 7 | 6 | 1 [-6, 8] | 5 | 6 | -1 [-7, 5] |
| SmolLM3 3B · JSON − SmolLM3 3B · Text | 36 | 0 | 36 [26, 47] | 74 | 3 | 71 [57, 85] |
| Qwen 1.5B · JSON + rule − Qwen 1.5B · JSON | 8 | 6 | 2 [-5, 9] | 23 | 7 | 16 [6, 27] |
| Qwen 1.5B · JSON + rule − Qwen 1.5B · Text + rule | 32 | 0 | 32 [22, 42] | 62 | 0 | 62 [49, 75] |
| Qwen 1.5B · JSON − Qwen 1.5B · Text | 29 | 0 | 29 [20, 39] | 45 | 0 | 45 [34, 57] |
| Qwen 1.5B · Schema − Qwen 1.5B · JSON | 2 | 25 | -23 [-33, -14] | 7 | 36 | -29 [-41, -17] |
| Qwen 1.5B · Text + rule − Qwen 1.5B · Text | 0 | 1 | -1 [-3, 0] | 0 | 1 | -1 [-3, 0] |
| Qwen 3B · JSON + rule − Qwen 1.5B · JSON + rule | 15 | 10 | 5 [-5, 14] | 26 | 50 | -24 [-40, -7] |
| Qwen 3B · JSON + rule − Qwen 3B · JSON | 3 | 2 | 1 [-3, 6] | 6 | 24 | -18 [-28, -8] |
| Qwen 3B · JSON + rule − Qwen 3B · Text + rule | 25 | 3 | 22 [13, 32] | 27 | 9 | 18 [7, 29] |
| Qwen 3B · JSON − Qwen 1.5B · JSON | 16 | 10 | 6 [-4, 16] | 36 | 26 | 10 [-5, 25] |
| Qwen 3B · JSON − Qwen 3B · Text | 34 | 0 | 34 [24, 44] | 53 | 2 | 51 [39, 64] |
| Qwen 3B · Schema − Qwen 3B · JSON | 0 | 34 | -34 [-44, -24] | 1 | 56 | -55 [-67, -43] |
| Qwen 3B · Text + rule − Qwen 1.5B · Text + rule | 15 | 0 | 15 [8, 23] | 20 | 0 | 20 [12, 28] |
| Qwen 3B · Text + rule − Qwen 3B · Text | 13 | 0 | 13 [7, 20] | 16 | 1 | 15 [8, 23] |
| Qwen 3B · Text − Qwen 1.5B · Text | 2 | 1 | 1 [-2, 5] | 5 | 1 | 4 [0, 9] |
