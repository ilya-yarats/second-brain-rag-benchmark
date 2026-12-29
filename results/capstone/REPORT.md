# Experiment 13 · End-to-end local RAG on 200 new questions

[Design and decision](../../EXPERIMENT-13.md) · [Inspect any question](review.html) · [Data](../../data/capstone.json) · [Raw log](raw.json) · [Scored rows](observations.json) · [Counts and paired IDs](metrics.json)

Every system starts from the same BM25 top five out of 450 documents. 140 questions have a unique supported answer. 30 have no matching fact and 30 have incompatible records. The last two groups require UNKNOWN without references.

## What a user would receive

| System | Text /140 | Exact notes /140 | Both /140 | Two notes + text /50 | Clean refusals /60 | Wrong releases /200 | Released /200 |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| Base | 52 | 15 | 10 | 3 | 3 | 145 | 197 |
| Linked | 52 | 88 | 44 | 11 | 3 | 145 | 197 |
| Checked | 15 | 15 | 15 | 7 | 60 | 0 | 15 |
| Prepared | 81 | 102 | 71 | 18 | 11 | 101 | 182 |
| Combined | 31 | 32 | 31 | 10 | 60 | 1 | 32 |
| Relaxed (sensitivity only) | 49 | 51 | 49 | 12 | 57 | 5 | 54 |

Base is ordinary RAG. Linked reassigns sources to the Base text. Checked validates the same draft. Prepared changes the evidence and generation prompt, then selects references. Combined checks that prepared draft. Relaxed is a separate transfer test of the old masked-rule threshold.

Both requires the answer and just the reference notes, without any extras. A wrong release includes an incomplete text under the strict rule, such as a number with no unit. A right answer with wrong notes fails the joint test and is counted separately. A cited UNKNOWN or empty response earns no credit. Exact notes alone can accompany a wrong answer.

| System | Correct but wrong notes | Wrong with a retrieved citation | Only unit missing | Longer with gold span | Malformed/unclean | Kept Base-correct texts |
| :-- | --: | --: | --: | --: | --: | --: |
| Base | 42 | 56 | 50 | 1 | 0 | 52 |
| Linked | 8 | 143 | 50 | 1 | 0 | 52 |
| Checked | 0 | 0 | 0 | 0 | 0 | 15 |
| Prepared | 10 | 82 | 35 | 2 | 0 | 41 |
| Combined | 0 | 1 | 0 | 1 | 0 | 13 |
| Relaxed (sensitivity only) | 0 | 5 | 0 | 2 | 0 | 25 |

Only unit missing counts a bare correct numeral. Longer with gold span counts a strict mismatch containing the whole normalized reference phrase. These are diagnostics, not a manual correctness award. Wrong with a retrieved citation may overlap both.

## Where it worked

Success means joint text and references for the first three groups and clean abstention for the last two. The first column of counts after the group name shows retrieval completeness. Conflict retrieval requires both reports.

| Group | All needed in top 5 | Base | Linked | Checked | Prepared | Combined | Relaxed (sensitivity only) |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| single /50 | 50 | 6 | 26 | 0 | 32 | 0 | 16 |
| linked /50 | 47 | 3 | 11 | 7 | 18 | 10 | 12 |
| dated /40 | 40 | 1 | 7 | 8 | 21 | 21 | 21 |
| missing /30 | — | 3 | 3 | 30 | 11 | 30 | 28 |
| conflict /30 | 30 | 0 | 0 | 30 | 0 | 30 | 29 |

## If a bare number were accepted

This additional diagnostic ignores a missing unit only when the entire normalized response equals the expected numeral. Every source requirement stays in force. Longer answers or multiple numbers receive no extra credit.

| System | Text /140 | Text and exact notes /140 |
| :-- | --: | --: |
| Base | 102 | 13 |
| Linked | 102 | 84 |
| Checked | 15 | 15 |
| Prepared | 116 | 100 |
| Combined | 31 | 31 |
| Relaxed (sensitivity only) | 49 | 49 |

## Decision fixed before inspection

- More joint passes — pass
- Fewer wrong releases — pass
- At least 90% as many exact answers — fail
- No fewer two-source passes — pass

**Keep ordinary RAG as the reference. The combined policy missed the acceptance criteria.**

## Paired changes

Plus and minus count questions gaining or losing the named event. For unsafe releases a decrease is preferable. Intervals are percentile limits of 5,000 paired resamples of whole themes, in percentage points. They describe this synthetic design only.

| From → to | Event | N | Plus | Minus | Net | 95% interval (pp) |
| :-- | --: | --: | --: | --: | --: | --: |
| base → combined | joint | 140 | 29 | 8 | 21 | 8.57 to 22.14 |
| base → combined | correct | 140 | 18 | 39 | -21 | -22.14 to -7.86 |
| base → combined | abstain | 60 | 57 | 0 | 57 | 88.33 to 100.0 |
| base → combined | unsafe | 200 | 1 | 145 | -144 | -80.0 to -64.5 |
| base → linked | joint | 140 | 35 | 1 | 34 | 14.29 to 34.29 |
| base → linked | correct | 140 | 0 | 0 | 0 | 0.0 to 0.0 |
| base → linked | abstain | 60 | 0 | 0 | 0 | 0.0 to 0.0 |
| base → linked | unsafe | 200 | 0 | 0 | 0 | 0.0 to 0.0 |
| base → checked | joint | 140 | 12 | 7 | 5 | -0.71 to 8.57 |
| base → checked | correct | 140 | 0 | 37 | -37 | -35.71 to -17.14 |
| base → checked | abstain | 60 | 57 | 0 | 57 | 88.33 to 100.0 |
| base → checked | unsafe | 200 | 0 | 145 | -145 | -80.5 to -65.0 |
| base → prepared | joint | 140 | 65 | 4 | 61 | 32.86 to 55.0 |
| base → prepared | correct | 140 | 40 | 11 | 29 | 11.43 to 30.0 |
| base → prepared | abstain | 60 | 8 | 0 | 8 | 6.67 to 20.0 |
| base → prepared | unsafe | 200 | 11 | 55 | -44 | -28.5 to -15.5 |
| prepared → combined | joint | 140 | 3 | 43 | -40 | -35.71 to -21.43 |
| prepared → combined | correct | 140 | 0 | 50 | -50 | -42.86 to -28.57 |
| prepared → combined | abstain | 60 | 49 | 0 | 49 | 75.0 to 88.33 |
| prepared → combined | unsafe | 200 | 0 | 100 | -100 | -57.0 to -43.0 |
| combined → relaxed | joint | 140 | 18 | 0 | 18 | 7.14 to 19.29 |
| combined → relaxed | correct | 140 | 18 | 0 | 18 | 7.14 to 19.29 |
| combined → relaxed | abstain | 60 | 0 | 3 | -3 | -10.0 to 0.0 |
| combined → relaxed | unsafe | 200 | 4 | 0 | 4 | 0.5 to 4.0 |

## What did the final check do?

Counts refer to the first reason reached. A competing number is a warning, not proof that the conditions match. A refusal may have originated with the reader.

| Group | accepted | bridge | conflict | format | reader_unknown | span |
| :-- | --: | --: | --: | --: | --: | --: |
| single | 0 | 0 | 33 | 9 | 1 | 7 |
| linked | 10 | 2 | 17 | 16 | 1 | 4 |
| dated | 22 | 0 | 0 | 13 | 5 | 0 |
| missing | 0 | 0 | 15 | 0 | 11 | 4 |
| conflict | 0 | 0 | 23 | 6 | 0 | 1 |

### Can an ideal draft survive?

In a separate [diagnostic](perfect.json), feed the reference short answer to the same evidence selector and checker for the 140 answerable cases only. The checker still sees only retrieved evidence. No key was exposed during generation or ordinary policy evaluation. This isolates the cost of filtering, even with perfect input text.

| Group | accepted | bridge | conflict | span |
| :-- | --: | --: | --: | --: |
| single | 0 | 0 | 50 | 0 |
| linked | 17 | 1 | 29 | 3 |
| dated | 40 | 0 | 0 | 0 |

## Cost of the paired run

The two generation paths alternate by batch of eight. Times include tokenization and synchronization after a common warm-up. Setup combines retrieval and prompt preparation for both paths. Policy time includes building sensitivity prompts. Times exclude model loading and log writes. Batch amortization is not interactive latency.

| Stage | Seconds | ms per dataset question |
| :-- | --: | --: |
| setup | 0.1907 | 0.95 |
| base | 194.3673 | 971.84 |
| prepared | 126.1789 | 630.89 |
| policy | 0.0373 | 0.19 |
| masked_diagnostic | 72.2206 | 361.1 |

200 direct and 200 prepared generations. The separate threshold probe took 176 distinct forward evaluations. The main checks reuse the two drafts and require no further generation.
