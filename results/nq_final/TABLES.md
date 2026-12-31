# Study 7 · Full outcome tables

[Interpretation](REPORT.md) · [Definitions](README.md) · [Recorded decisions](decisions.json) · [Metrics](metrics.json)

S = both readings support the answer. N = both find insufficient or contrary evidence. U = all other pairs. S, N and U sum to deliveries. Risk divides N by deliveries. Exact denotes the normalized reference answer. Joint requires exact text, support and a citation to an accepted location. Null pages have no short reference. A miss or hit is specific to each retrieval method.

## All questions

| Arm | n | Sent | S | N | U | Risk | N+U | Location | Exact | Exact + S | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 500 | 266 | 185 | 27 | 54 | 10.2% | 81 | 159 | 124 | 96 | 82 |
| Search | 500 | 332 | 229 | 29 | 74 | 8.7% | 103 | 197 | 152 | 118 | 94 |
| Check | 500 | 212 | 162 | 9 | 41 | 4.2% | 50 | 140 | 108 | 87 | 75 |
| Combined | 500 | 259 | 204 | 9 | 46 | 3.5% | 55 | 171 | 133 | 107 | 85 |

## Reference present

| Arm | n | Sent | S | N | U | Risk | N+U | Location | Exact | Exact + S | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 400 | 240 | 172 | 24 | 44 | 10.0% | 68 | 159 | 124 | 96 | 82 |
| Search | 400 | 297 | 214 | 25 | 58 | 8.4% | 83 | 197 | 152 | 118 | 94 |
| Check | 400 | 193 | 152 | 8 | 33 | 4.1% | 41 | 140 | 108 | 87 | 75 |
| Combined | 400 | 238 | 193 | 9 | 36 | 3.8% | 45 | 171 | 133 | 107 | 85 |

## No answer on reference page

| Arm | n | Sent | S | N | U | Risk | N+U | Location | Exact | Exact + S | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 100 | 26 | 13 | 3 | 10 | 11.5% | 13 | 0 | 0 | 0 | 0 |
| Search | 100 | 35 | 15 | 4 | 16 | 11.4% | 20 | 0 | 0 | 0 | 0 |
| Check | 100 | 19 | 10 | 1 | 8 | 5.3% | 9 | 0 | 0 | 0 | 0 |
| Combined | 100 | 21 | 11 | 0 | 10 | 0.0% | 10 | 0 | 0 | 0 | 0 |

## Reference in top five

| Arm | n | Sent | S | N | U | Risk | N+U | Location | Exact | Exact + S | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 255 | 193 | 153 | 11 | 29 | 5.7% | 40 | 159 | 113 | 90 | 82 |
| Search | 330 | 263 | 196 | 17 | 50 | 6.5% | 67 | 197 | 143 | 113 | 94 |
| Check | 255 | 165 | 138 | 6 | 21 | 3.6% | 27 | 140 | 98 | 81 | 75 |
| Combined | 330 | 219 | 178 | 8 | 33 | 3.7% | 41 | 171 | 127 | 103 | 85 |

## Reference outside top five

| Arm | n | Sent | S | N | U | Risk | N+U | Location | Exact | Exact + S | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 145 | 47 | 19 | 13 | 15 | 27.7% | 28 | 0 | 11 | 6 | 0 |
| Search | 70 | 34 | 18 | 8 | 8 | 23.5% | 16 | 0 | 9 | 5 | 0 |
| Check | 145 | 28 | 14 | 2 | 12 | 7.1% | 14 | 0 | 10 | 6 | 0 |
| Combined | 70 | 19 | 15 | 1 | 3 | 5.3% | 4 | 0 | 6 | 4 | 0 |

## Disposition of every proposal

The last three categories count verifier blocks. The classifier's decision can disagree with the evidence readings. Length stops overlap these columns.

| Arm | Sent | Null | Bad format | Bad ID | Blocked N | Blocked U | Bad verdict | Length |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 266 | 31 | 203 | 0 | 0 | 0 | 0 | 0 |
| Search | 332 | 20 | 148 | 0 | 0 | 0 | 0 | 0 |
| Check | 212 | 31 | 203 | 0 | 24 | 30 | 0 | 0 |
| Combined | 259 | 20 | 148 | 0 | 31 | 42 | 0 | 0 |

## Exploratory checks on format and attribution

Bare nulls are two separate null tokens outside a JSON object. They remain format errors. The last column counts exact, supported deliveries citing a different location.

| Arm | Bare nulls | Exact + N | Exact + U | Location + N | Other location, exact + S |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 198 | 4 | 24 | 8 | 14 |
| Search | 147 | 4 | 30 | 10 | 24 |
| Check | 198 | 3 | 18 | 6 | 12 |
| Combined | 147 | 3 | 23 | 7 | 22 |

## Paired changes in counts

Each comparison subtracts the second arm from the first. Brackets give descriptive 95% percentile intervals from 10,000 stratified draws. New and lost refer to individual questions, including those where search changed.

| Comparison | Sent | Exact + S | New / lost exact + S | N | New / prevented N | U | N + U |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| check-baseline | -54 [-68, -41] | -9 [-15, -4] | 0 / 9 | -18 [-26, -10] | 0 / 18 | -13 [-20, -7] | -31 [-42, -21] |
| combined-baseline | -7 [-28, 14] | 11 [-2, 25] | 30 / 19 | -18 [-28, -9] | 3 / 21 | -8 [-21, 5] | -26 [-42, -10] |
| combined-check | 47 [29, 66] | 20 [8, 33] | 30 / 10 | 0 [-6, 6] | 4 / 4 | 5 [-6, 16] | 5 [-7, 17] |
| combined-search | -73 [-89, -58] | -11 [-18, -5] | 0 / 11 | -20 [-29, -12] | 0 / 20 | -28 [-39, -18] | -48 [-62, -36] |
| search-baseline | 66 [48, 85] | 22 [9, 36] | 35 / 13 | 2 [-9, 13] | 17 / 15 | 20 [6, 35] | 22 [4, 40] |

The primary two-sided exact paired test of unsupported deliveries gives p = 0.000277162.

## Equal volume and sensitivity

Random retention within each group would leave 193 deliveries on reference questions and 19 on nulls in each arm. The first three columns show expectations under that rule. The last four use all deliveries and score one reading at a time.

| Arm | Expected exact + S | Expected N | Expected N + U | A exact + S | A N | B exact + S | B N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 77.20 | 21.49 | 64.18 | 100 | 27 | 96 | 28 |
| Search | 76.68 | 18.42 | 64.79 | 122 | 32 | 120 | 30 |
| Check | 87.00 | 9.00 | 50.00 | 89 | 9 | 87 | 10 |
| Combined | 86.77 | 7.30 | 45.54 | 110 | 11 | 108 | 10 |

## Check · Verifier decision by blind grade

| Verdict | S | N | U |
| --- | ---: | ---: | ---: |
| S | 162 | 9 | 41 |
| N | 6 | 9 | 9 |
| U | 17 | 9 | 4 |
| invalid | 0 | 0 | 0 |

## Combined · Verifier decision by blind grade

| Verdict | S | N | U |
| --- | ---: | ---: | ---: |
| S | 204 | 9 | 46 |
| N | 6 | 13 | 12 |
| U | 19 | 7 | 16 |
| invalid | 0 | 0 | 0 |

## Agreement on distinct cards

| A / B | S | N | U |
| --- | ---: | ---: | ---: |
| S | 295 | 0 | 9 |
| N | 0 | 50 | 3 |
| U | 9 | 2 | 85 |

## Recorded generation work

| Stage | Prompts | Batches | Output tokens | Batch seconds | Peak MLX GiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| alternative | 498 | 83 | 6303 | 2756.124 | 5.49 |
| baseline | 550 | 92 | 5913 | 3080.642 | 5.50 |
| verify | 453 | 76 | 453 | 380.654 | 2.37 |

Times sum measured batches. Model loading, warmup and scoring are excluded. The verifier serves both pipelines, with identical requests run once.
