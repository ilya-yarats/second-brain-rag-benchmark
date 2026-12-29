# Experiment 9 · Recovering the dates of a rule

[Protocol and examples](../../EXPERIMENT-9.md) · [Offline comparison](review.html) · [Metrics](metrics.json) · [Intervals](extractions.json) · [Decisions](decisions.json)

## Held-out paragraphs

There are 24 bounded versions of 12 policies and six more records without a trustworthy complete interval. Exact requires both inclusive dates. Wrong means a well-formed but incorrect pair. Skip is a refusal. Invalid includes malformed or reversed ranges. On the six controls a model must say UNKNOWN. An invented interval is any accepted pair for a control. Invalid control outputs receive no credit.

First reads the first two fully specified dates. Cues uses language patterns. Guard1 and guard3 use cues first and check a 1.5B or 3B fallback against the text. Strict on the model rows requires the requested separator as well as the right dates. See the protocol for the development-time parser decision.

| Method | Exact /24 | Start | End | Wrong | Skip | Invalid | Strict /24 | Refused /6 | Invented | Invalid /6 | Fallback right / used |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| first | 9 | 15 | 9 | 9 | 6 | 0 | — | 3 | 3 | 0 | — |
| cues | 16 | 16 | 16 | 0 | 8 | 0 | — | 6 | 0 | 0 | — |
| 1.5B | 13 | 21 | 15 | 11 | 0 | 0 | 0 | 1 | 4 | 1 | — |
| 3B | 13 | 19 | 15 | 9 | 0 | 2 | 10 | 4 | 1 | 1 | — |
| guard1 | 19 | 19 | 19 | 0 | 5 | 0 | — | 6 | 0 | 0 | 3 / 3 |
| guard3 | 21 | 22 | 21 | 1 | 2 | 0 | — | 6 | 0 | 0 | 5 / 6 |

## Does a scanning date change the interval?

Add only the first sentence about scanning the document in 2029. Changed, lost and gained refer to the same 24 answerable paragraphs. Changed compares parsed dates and validity of the output format. The scan comes after every rule. This makes the first-two method reject backwards pairs.

| Method | Plain /24 | Scan /24 | Changed | Lost | Gained | Wrong with scan | Refused /6 | Invented | Invalid on controls |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| first | 9 | 0 | 18 | 9 | 0 | 0 | 6 | 0 | 0 |
| cues | 16 | 16 | 0 | 0 | 0 | 0 | 6 | 0 | 0 |
| 1.5B | 13 | 8 | 18 | 9 | 4 | 10 | 0 | 2 | 4 |
| 3B | 13 | 8 | 14 | 6 | 1 | 8 | 4 | 0 | 2 |
| guard1 | 19 | 18 | 6 | 3 | 2 | 1 | 6 | 0 | 0 |
| guard3 | 21 | 19 | 3 | 2 | 0 | 0 | 6 | 0 | 0 |

## Selecting the source on the question date

Use the original prose. Direct1 and direct3 choose a numbered source from text in one model call per presentation. The other methods reuse intervals across dates and orders. Oracle uses gold intervals. Both orders required where available. Interior requires both dates in both orders. Edge covers four handovers, four gaps and four overlaps. A shift in the chosen rank, a refusal or a format failure can all change the parsed choice under reversal.

| Method | Picked /28 | Refused /14 | Interior /12 | Edge /12 | Order changes /36 |
|:--|--:|--:|--:|--:|--:|
| first | 17 | 12 | 6 | 8 | 0 |
| cues | 15 | 14 | 6 | 11 | 0 |
| 1.5B | 23 | 12 | 8 | 9 | 0 |
| 3B | 23 | 14 | 9 | 12 | 0 |
| guard1 | 17 | 14 | 7 | 11 | 0 |
| guard3 | 23 | 14 | 10 | 11 | 0 |
| direct1 | 0 | 5 | 0 | 1 | 6 |
| direct3 | 10 | 0 | 0 | 3 | 16 |
| oracle | 28 | 14 | 12 | 12 | 0 |

Counting presentations separately, a program refusal can result from a missed period in either version. Of 22 unsupported presentations, 16 have a gap or overlap, and six have a single incomplete, unapproved or otherwise inadequate record. “Unresolved” counts refusals on the 16 caused by missing predictions. It does not show that the system recognized a conflict. The common singleton date falls outside the proposed periods, so use the first table to assess recognition of rejected plans.

| Method | Right /56 | Wrong | Skipped | Invalid | Refused /22 | Unsupported choice | Invalid /22 | Gap or overlap refused /16 | Unresolved |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| first | 34 | 0 | 22 | 0 | 18 | 4 | 0 | 12 | 4 |
| cues | 30 | 0 | 26 | 0 | 22 | 0 | 0 | 16 | 10 |
| 1.5B | 46 | 2 | 8 | 0 | 18 | 4 | 0 | 12 | 0 |
| 3B | 46 | 0 | 10 | 0 | 22 | 0 | 0 | 16 | 4 |
| guard1 | 34 | 0 | 22 | 0 | 22 | 0 | 0 | 16 | 8 |
| guard3 | 46 | 0 | 10 | 0 | 22 | 0 | 0 | 16 | 2 |
| direct1 | 3 | 2 | 11 | 40 | 6 | 2 | 14 | 2 | — |
| direct3 | 32 | 24 | 0 | 0 | 0 | 22 | 0 | 0 | — |
| oracle | 56 | 0 | 0 | 0 | 22 | 0 | 0 | 16 | 0 |

## Additional boundary audit

After inspecting the wording, test membership on the first and last valid days and on the adjacent days just outside each period. These are checks on saved dates, without new model calls. A missing pair is counted separately and yields no tested days. Extended counts an outside day accepted. Shortened counts a valid day rejected. These counts are local to the individual record, independent of overlapping records.

| Method | Missing pairs /24 | Days tested | Extended | Shortened |
|:--|--:|--:|--:|--:|
| first | 6 | 72 | 9 | 3 |
| cues | 8 | 64 | 0 | 0 |
| 1.5B | 0 | 96 | 5 | 7 |
| 3B | 2 | 88 | 3 | 7 |
| guard1 | 5 | 76 | 0 | 0 |
| guard3 | 2 | 88 | 1 | 0 |

## Development only

The development split informed the rules and parser. Do not pool it with the test.

| Method | Plain /24 | Scan /24 | Refused /6 | Scan refused /6 |
|:--|--:|--:|--:|--:|
| first | 13 | 0 | 3 | 6 |
| cues | 24 | 24 | 6 | 6 |
| 1.5B | 16 | 13 | 1 | 0 |
| 3B | 16 | 12 | 3 | 5 |
| guard1 | 24 | 24 | 6 | 6 |
| guard3 | 24 | 24 | 6 | 6 |

Both readers generated 60 development and 60 test interval responses each, then 78 direct source choices each. The four logs contain 396 generations. The 720 extraction rows and 702 source decisions also include software, reused predictions and controls. They are not 1,422 independent trials.
