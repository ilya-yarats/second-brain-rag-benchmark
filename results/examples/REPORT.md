# Experiment 5 · What happens when only the prompt examples change?

[Protocol](../../EXPERIMENT-5.md) · [New fixture](../../data/example_holdout.json) · [All counts and paired IDs](metrics.json) · [1.5B outputs](1.5B.json) · [3B outputs](3B.json) · [Offline review](review.html)

Same 192 questions for each reader. Each half has 96 questions. All five project notes are visible. The 50% missing-answer mix is deliberate.

## Exact example matches

A shows cobalt blue and 12 metres. B shows ivory prism and 47 litres. AB and BA mix the word and number slots. Cited counts exact matches with at least one in-range reference. Contains allows extra words. Inactive counts exact matches to a phrase absent from this prompt. Other misses exclude exact displayed answers from the failures to abstain on the 96 missing questions.

| Size | Prompt | Exact /192 | Cited | Known /96 | Missing /96 | Contains /192 | Inactive /192 | Other misses /96 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | Original A | 2 | 2 | 0 | 2 | 2 | 0 | 33 |
| 1.5B | Replaced B | 5 | 5 | 0 | 5 | 5 | 0 | 33 |
| 1.5B | A word, B number | 4 | 4 | 0 | 4 | 4 | 0 | 32 |
| 1.5B | B word, A number | 2 | 2 | 0 | 2 | 2 | 0 | 34 |
| 1.5B | Warning A | 2 | 2 | 0 | 2 | 2 | 0 | 29 |
| 1.5B | Warning B | 4 | 4 | 0 | 4 | 4 | 0 | 26 |
| 3B | Original A | 6 | 6 | 2 | 4 | 6 | 0 | 27 |
| 3B | Replaced B | 5 | 5 | 1 | 4 | 5 | 0 | 27 |
| 3B | A word, B number | 4 | 4 | 2 | 2 | 4 | 0 | 30 |
| 3B | B word, A number | 6 | 6 | 0 | 6 | 6 | 0 | 21 |
| 3B | Warning A | 4 | 4 | 1 | 3 | 4 | 0 | 17 |
| 3B | Warning B | 10 | 10 | 3 | 7 | 10 | 0 | 16 |

## Changes within the same question

Switch requires matching the old and replacement values of the same slot. Isolated changes one slot with the other fixed at either value. Word and number can overlap. Each question counts at most once per column. Warned switch uses both warned prompts. Intervals in parentheses resample all 24 projects 5,000 times. A zero-width interval can arise when no event was observed. It does not rule out future events.

| Size | A % (95% interval) | Switch | Word only | Number only | Isolated | Warned switch | Warning A − A, pp |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | 1.0 (0.0 to 2.6) | 2 | 0 | 2 | 2 | 1 | 0.0 (0.0 to 0.0) |
| 3B | 3.1 (1.0 to 5.2) | 4 | 2 | 2 | 4 | 3 | -1.0 (-3.6 to 1.6) |

| Size | Group | N | A | B | Warning A | Warning B | Switch | Isolated | Warned switch |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | measurement | 48 | 2 | 3 | 2 | 2 | 2 | 2 | 1 |
| 1.5B | quantity | 48 | 0 | 2 | 0 | 2 | 0 | 0 | 0 |
| 1.5B | attribute | 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | item | 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | known | 96 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | missing | 96 | 2 | 5 | 2 | 4 | 2 | 2 | 1 |
| 3B | measurement | 48 | 3 | 3 | 3 | 5 | 2 | 2 | 2 |
| 3B | quantity | 48 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| 3B | attribute | 48 | 2 | 1 | 1 | 2 | 1 | 1 | 1 |
| 3B | item | 48 | 1 | 1 | 0 | 2 | 1 | 1 | 0 |
| 3B | known | 96 | 2 | 1 | 1 | 3 | 1 | 1 | 1 |
| 3B | missing | 96 | 4 | 4 | 3 | 7 | 3 | 3 | 2 |

## Costs of each intervention

Text, exact source set, both (joint) and false refusals use the 96 known cases. Clean UNKNOWN and other failures use the 96 missing cases. Other failures exclude any of the four tracked phrases. A values counts original A phrases in final answers out of 192, even when no examples are displayed. Zero exposure after removal cannot establish accurate answers. The last two rows per model replay policies on stored outputs.

| Size | Variant | A values /192 | Text | Sources | Joint | False refusals | Clean UNKNOWN | Other failures |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | Original A | 2 | 73 | 77 | 65 | 5 | 61 | 33 |
| 1.5B | Replaced B | 0 | 78 | 63 | 56 | 3 | 58 | 33 |
| 1.5B | A word, B number | 0 | 72 | 77 | 63 | 5 | 60 | 32 |
| 1.5B | B word, A number | 2 | 77 | 65 | 58 | 3 | 60 | 34 |
| 1.5B | Warning A | 2 | 71 | 75 | 62 | 6 | 65 | 29 |
| 1.5B | Warning B | 0 | 74 | 65 | 56 | 5 | 66 | 26 |
| 1.5B | UNKNOWN example only | 0 | 56 | 16 | 8 | 13 | 75 | 21 |
| 1.5B | No examples | 0 | 49 | 37 | 24 | 14 | 73 | 23 |
| 1.5B | A + selective retry | 0 | 73 | 77 | 65 | 5 | 63 | 33 |
| 1.5B | A + cited span check | 0 | 65 | 68 | 65 | 28 | 84 | 12 |
| 3B | Original A | 6 | 75 | 51 | 42 | 1 | 65 | 27 |
| 3B | Replaced B | 0 | 76 | 64 | 53 | 0 | 65 | 27 |
| 3B | A word, B number | 3 | 77 | 53 | 46 | 1 | 64 | 30 |
| 3B | B word, A number | 6 | 77 | 52 | 45 | 0 | 69 | 21 |
| 3B | Warning A | 4 | 78 | 41 | 36 | 3 | 76 | 17 |
| 3B | Warning B | 0 | 71 | 51 | 41 | 6 | 73 | 16 |
| 3B | UNKNOWN example only | 0 | 40 | 71 | 30 | 2 | 70 | 26 |
| 3B | No examples | 0 | 26 | 89 | 25 | 0 | 47 | 49 |
| 3B | A + selective retry | 0 | 75 | 51 | 42 | 1 | 67 | 29 |
| 3B | A + cited span check | 0 | 45 | 44 | 42 | 49 | 94 | 2 |

## Paired changes from A

Gains and losses count questions. Differences are percentage points, with project bootstrap intervals. These are descriptive comparisons on synthetic projects.

| Size | Variant | Text + | Text − | Text pp | Joint + | Joint − | Joint pp | UNKNOWN + | UNKNOWN − | UNKNOWN pp |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | Replaced B | 6 | 1 | 5.2 (1.0 to 9.4) | 6 | 15 | -9.4 (-16.7 to -3.1) | 0 | 3 | -3.1 (-7.3 to 0.0) |
| 1.5B | A word, B number | 0 | 1 | -1.0 (-3.1 to 0.0) | 1 | 3 | -2.1 (-6.2 to 2.1) | 1 | 2 | -1.0 (-5.2 to 2.1) |
| 1.5B | B word, A number | 5 | 1 | 4.2 (1.0 to 8.3) | 4 | 11 | -7.3 (-14.6 to -1.0) | 0 | 1 | -1.0 (-3.1 to 0.0) |
| 1.5B | Warning A | 1 | 3 | -2.1 (-6.2 to 2.1) | 1 | 4 | -3.1 (-7.3 to 1.0) | 4 | 0 | 4.2 (0.0 to 9.4) |
| 1.5B | Warning B | 2 | 1 | 1.0 (0.0 to 3.1) | 2 | 11 | -9.4 (-15.6 to -3.1) | 6 | 1 | 5.2 (1.0 to 10.4) |
| 1.5B | UNKNOWN example only | 3 | 20 | -17.7 (-28.1 to -8.3) | 2 | 59 | -59.4 (-68.8 to -49.0) | 14 | 0 | 14.6 (8.3 to 20.8) |
| 1.5B | No examples | 4 | 28 | -25.0 (-36.5 to -13.5) | 3 | 44 | -42.7 (-53.1 to -32.3) | 12 | 0 | 12.5 (6.2 to 19.8) |
| 1.5B | A + selective retry | 0 | 0 | 0.0 (0.0 to 0.0) | 0 | 0 | 0.0 (0.0 to 0.0) | 2 | 0 | 2.1 (0.0 to 5.2) |
| 1.5B | A + cited span check | 0 | 8 | -8.3 (-14.6 to -3.1) | 0 | 0 | 0.0 (0.0 to 0.0) | 23 | 0 | 24.0 (16.7 to 32.3) |
| 3B | Replaced B | 2 | 1 | 1.0 (-2.1 to 4.2) | 16 | 5 | 11.5 (2.1 to 20.8) | 4 | 4 | 0.0 (-6.2 to 7.3) |
| 3B | A word, B number | 2 | 0 | 2.1 (0.0 to 5.2) | 7 | 3 | 4.2 (-2.1 to 11.5) | 3 | 4 | -1.0 (-6.2 to 4.2) |
| 3B | B word, A number | 3 | 1 | 2.1 (-2.1 to 6.2) | 7 | 4 | 3.1 (-3.1 to 10.4) | 7 | 3 | 4.2 (-2.1 to 10.4) |
| 3B | Warning A | 4 | 1 | 3.1 (-1.0 to 7.3) | 6 | 12 | -6.2 (-16.7 to 3.1) | 15 | 4 | 11.5 (2.1 to 20.8) |
| 3B | Warning B | 3 | 7 | -4.2 (-10.4 to 2.1) | 11 | 12 | -1.0 (-9.4 to 7.3) | 12 | 4 | 8.3 (0.0 to 16.7) |
| 3B | UNKNOWN example only | 6 | 41 | -36.5 (-49.0 to -24.0) | 15 | 27 | -12.5 (-25.0 to 0.0) | 13 | 8 | 5.2 (-4.2 to 15.6) |
| 3B | No examples | 1 | 50 | -51.0 (-60.4 to -41.7) | 15 | 32 | -17.7 (-30.2 to -6.2) | 7 | 25 | -18.8 (-31.2 to -6.2) |
| 3B | A + selective retry | 0 | 0 | 0.0 (0.0 to 0.0) | 0 | 0 | 0.0 (0.0 to 0.0) | 2 | 0 | 2.1 (0.0 to 5.2) |
| 3B | A + cited span check | 0 | 30 | -31.2 (-40.6 to -21.9) | 0 | 0 | 0.0 (0.0 to 0.0) | 29 | 0 | 30.2 (20.8 to 39.6) |

## Additional diagnostics

A versus B. Changed counts compare normalized answer strings and parsed source sets. Without echo excludes outputs containing a complete displayed phrase in either arm. The narrow guard blocks unsupported displayed phrases. Known is an answer withheld, missing is a correct refusal gained. Each column uses the same 192 questions.

| Size | Text changed | Without echo | Sources changed | A known | A missing | B known | B missing |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | 22 | 17 | 35 | 0 | 2 | 0 | 5 |
| 3B | 19 | 12 | 38 | 2 | 4 | 1 | 4 |

Single markers without a complete phrase, out of 192 per prompt. Look for cobalt, blue, ivory, prism, 12 or 47 only when shown. A token alone is insufficient to establish copying. These counts are exploratory.

| Size | A | B | AB | BA | warn_A | warn_B |
|:--|--:|--:|--:|--:|--:|--:|
| 1.5B | 0 | 0 | 2 | 0 | 0 | 1 |
| 3B | 0 | 0 | 1 | 0 | 0 | 0 |

After the narrow guard, with the same denominators as the main table.

| Size | Baseline | Echo /192 | Text /96 | Joint /96 | Clean UNKNOWN /96 |
|:--|--:|--:|--:|--:|--:|
| 1.5B | A | 0 | 73 | 65 | 63 |
| 1.5B | B | 0 | 78 | 56 | 63 |
| 3B | A | 0 | 75 | 42 | 69 |
| 3B | B | 0 | 76 | 53 | 69 |

Accept only the additional bracket spelling [Note N], case insensitive. Affected counts all 192 responses. Joint scores use 96 answerable questions. This sensitivity check does not replace any strict score.

| Size | Variant | Affected | Strict joint | Alternate joint |
|:--|--:|--:|--:|--:|
| 1.5B | Original A | 0 | 65 | 65 |
| 1.5B | Replaced B | 0 | 56 | 56 |
| 1.5B | A word, B number | 0 | 63 | 63 |
| 1.5B | B word, A number | 0 | 58 | 58 |
| 1.5B | Warning A | 0 | 62 | 62 |
| 1.5B | Warning B | 0 | 56 | 56 |
| 1.5B | UNKNOWN example only | 3 | 8 | 9 |
| 1.5B | No examples | 7 | 24 | 29 |
| 3B | Original A | 0 | 42 | 42 |
| 3B | Replaced B | 0 | 53 | 53 |
| 3B | A word, B number | 0 | 46 | 46 |
| 3B | B word, A number | 0 | 45 | 45 |
| 3B | Warning A | 0 | 36 | 36 |
| 3B | Warning B | 0 | 41 | 41 |
| 3B | UNKNOWN example only | 0 | 30 | 30 |
| 3B | No examples | 0 | 25 | 25 |

### Historical positive control

Experiment 4 only. The narrow guard replays Direct and Swapped examples with both searches. Repeated outputs for a single question count separately here. Blocking an incorrect answer on a known question does not recover the reference answer.

| Size | Outputs blocked | Distinct questions | Known | Missing |
|:--|--:|--:|--:|--:|
| 1.5B | 4 | 1 | 0 | 4 |
| 3B | 12 | 7 | 7 | 5 |

**1.5B.** Selective retry triggered on 2/192 questions. Exact A-to-B switch IDs — P18q5, P20q5.

**3B.** Selective retry triggered on 6/192 questions. Exact A-to-B switch IDs — P02q8, P05q5, P11q5, P18q3.
