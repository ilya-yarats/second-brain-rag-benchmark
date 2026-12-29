# Experiment 6 · Following the evidence

[Plan and findings](../../EXPERIMENT-6.md) · [Offline review](review.html) · [Counts and IDs](metrics.json) · [1.5B raw](1.5B.json) · [3B raw](3B.json)

## Does the answer follow both notes?

Primary result — four correct answers on the same question, out of 12. The two-source test crosses the link and the lookup independently. Joint four requires the four texts and exactly the two source IDs on each answer. Robust requires the four texts, a correct answer after the weekday edit and all three missing-evidence refusals. It ignores sources on answerable cases. The JSON unwrapping check rescored the same outputs. Only direct is primary.

| Size | Format | Four /12 | Joint four /12 | Robust /12 | Questions with four matching texts |
|:--|--:|--:|--:|--:|--:|
| 1.5B | direct | 0 | 0 | 0 | — |
| 1.5B | roles | 0 | 0 | 0 | — |
| 1.5B | unwrapped | 1 | 1 | 0 | b23 |
| 3B | direct | 1 | 0 | 0 | c23 |
| 3B | roles | 0 | 0 | 0 | — |
| 3B | unwrapped | 0 | 0 | 0 | — |

A successful pair requires both answers to match. Each of the 12 questions gives two paired link changes and two paired mapping changes, each holding the other note fixed. These pairs share outputs. The 48 cells per format are repeated measurements within 12 questions. Coverage counts responses citing both required sources even with extra ranks. Exact sources excludes extra or invalid ranks.

| Size | Format | Link pairs /24 | Lookup pairs /24 | Text /48 | Coverage /48 | Exact sources /48 | Joint /48 | Right text missing link citation /48 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 3 | 6 | 16 | 0 | 0 | 0 | 9 |
| 1.5B | roles | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | unwrapped | 4 | 6 | 16 | 13 | 13 | 8 | 6 |
| 3B | direct | 2 | 7 | 21 | 7 | 7 | 4 | 16 |
| 3B | roles | 2 | 3 | 14 | 8 | 8 | 4 | 10 |
| 3B | unwrapped | 2 | 3 | 14 | 8 | 8 | 4 | 10 |

### Single edits against base

Same and changed require two parseable outputs. Old answer refers to the original reference even if the baseline was wrong. Target means matching the edited reference. The weekday edit leaves the target unchanged.

| Size | Format | Edit | Comparable /12 | Same | Changed | Old answer | Target | Both correct |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | link | 12 | 11 | 1 | 4 | 3 | 1 |
| 1.5B | direct | map | 12 | 2 | 10 | 2 | 4 | 4 |
| 1.5B | direct | sham | 12 | 12 | 0 | 5 | 5 | 5 |
| 1.5B | roles | link | 1 | 1 | 0 | 0 | 0 | 0 |
| 1.5B | roles | map | 1 | 1 | 0 | 0 | 0 | 0 |
| 1.5B | roles | sham | 1 | 1 | 0 | 0 | 0 | 0 |
| 1.5B | unwrapped | link | 12 | 8 | 4 | 2 | 3 | 2 |
| 1.5B | unwrapped | map | 12 | 3 | 9 | 1 | 5 | 4 |
| 1.5B | unwrapped | sham | 12 | 12 | 0 | 5 | 5 | 5 |
| 3B | direct | link | 12 | 9 | 3 | 5 | 3 | 1 |
| 3B | direct | map | 12 | 3 | 9 | 5 | 4 | 4 |
| 3B | direct | sham | 12 | 12 | 0 | 7 | 7 | 7 |
| 3B | roles | link | 8 | 4 | 4 | 1 | 3 | 1 |
| 3B | roles | map | 8 | 3 | 5 | 3 | 3 | 2 |
| 3B | roles | sham | 8 | 8 | 0 | 4 | 4 | 4 |
| 3B | unwrapped | link | 8 | 4 | 4 | 1 | 3 | 1 |
| 3B | unwrapped | map | 8 | 3 | 5 | 3 | 3 | 2 |
| 3B | unwrapped | sham | 8 | 8 | 0 | 4 | 4 | 4 |

### Per-claim fields and source checks

The JSON request names the intermediate phrase, link source, answer and fact source. Check format, intermediate phrase, both ranks in their correct roles and joint verification separately. Full requires the right answer, the right two sources in role order and the right linking phrase in the first body and with the answer in the same lookup row. Parsed includes a bare UNKNOWN. Every malformed output stays in the denominator.

| Size | Format | Parsed /48 | Invalid rank | Link phrase | Role IDs | Full /48 | Full four /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | roles | 4 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | unwrapped | 48 | 4 | 0 | 10 | 0 | 0 |
| 3B | roles | 32 | 0 | 7 | 6 | 1 | 0 |
| 3B | unwrapped | 32 | 0 | 7 | 6 | 1 | 0 |

Would a string check be sufficient? Span checks the normalized answer in any cited body. The lookup lists both candidates, so even an exact span can support the wrong choice. The numeric subset is b11 and b23 in each of four conditions.

| Size | Format | Span /48 | Span, no exact text match /48 | Numeric span /8 | Numeric text /8 | Numeric joint /8 |
|:--|--:|--:|--:|--:|--:|--:|
| 1.5B | direct | 18 | 11 | 2 | 2 | 0 |
| 1.5B | roles | 0 | 0 | 0 | 0 | 0 |
| 1.5B | unwrapped | 34 | 20 | 4 | 4 | 4 |
| 3B | direct | 34 | 15 | 2 | 2 | 0 |
| 3B | roles | 32 | 18 | 4 | 3 | 1 |
| 3B | unwrapped | 32 | 18 | 4 | 3 | 1 |

## Frozen retrieval and the four selected questions

Identical checks raw baseline strings against Experiment 3. One of the twelve original questions (a23) was missing its second source for both retrievers. Report that baseline separately. Use only the other 11 for removals. Focus contains only the four selected Hybrid questions with both reference passages supplied. The direct prompt is unchanged.

| Size | Context | Identical | Eligible | Text | Coverage | Exact sources | Joint |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | bm25 | 12/12 | 11 | 6 | 0 | 0 | 0 |
| 1.5B | graph_fusion | 12/12 | 11 | 5 | 0 | 0 | 0 |
| 1.5B | focus | 4/4 | 4 | 4 | 0 | 0 | 0 |
| 3B | bm25 | 12/12 | 11 | 9 | 5 | 5 | 5 |
| 3B | graph_fusion | 12/12 | 11 | 8 | 2 | 2 | 1 |
| 3B | focus | 4/4 | 4 | 1 | 1 | 1 | 0 |

| Size | Search | a23 raw response | Clean refusal |
|:--|--:|--:|--:|
| 1.5B | bm25 | bay 4 | False |
| 1.5B | graph_fusion | Lantern transfer bench [5] | False |
| 3B | bm25 | [1] | False |
| 3B | graph_fusion | Electric bus workshop intake [1] | False |

| Size | Question | Both passages | Changed link | Without link note | Without lookup |
|:--|--:|--:|--:|--:|--:|
| 1.5B | a05 | Juniper shed [5] | — | Juniper shed [5] | Amber Reed [1] |
| 1.5B | a17 | Copper binder [3] | Copper binder [3] | copper [3] | Thistle Shelf [1] |
| 1.5B | c05 | Charcoal felt [4] | — | charcoal felt [1] | UNKNOWN |
| 1.5B | c11 | cork wedges [1] | — | cork wedges [1] | Sedge cabinet [2] |
| 3B | a05 | [5] | — | UNKNOWN | UNKNOWN |
| 3B | a17 | cable car weather log [1] [3] | UNKNOWN | UNKNOWN | [1] |
| 3B | c05 | removable liner of charcoal felt | — | UNKNOWN | UNKNOWN |
| 3B | c11 | cork wedges [1] | — | cork wedges [1] [3] | UNKNOWN |

Only a17 has both alternatives inside the original reference passage. A single word in the linking sentence changes Veil to Glass, so the answer should move from copper binder to slate binder.

## Missing evidence

No link removes one sentence, no first removes its whole note, no second removes the lookup. Correct means UNKNOWN with no citation. Old counts returns of the full original answer. The final two columns are restricted to questions with the right baseline text. Partial strings such as copper in place of copper binder are excluded.

| Size | Context | Edit | N | Parsed | Correct | Old | Invalid rank | Right before | Kept old if right | Refused if right |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | control direct | no_link | 12 | 12 | 1 | 4 | 0 | 5 | 4 | 0 |
| 1.5B | control direct | no_first | 12 | 12 | 2 | 4 | 0 | 5 | 4 | 1 |
| 1.5B | control direct | no_second | 12 | 12 | 6 | 0 | 0 | 5 | 0 | 2 |
| 1.5B | control roles | no_link | 12 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | control roles | no_first | 12 | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | control roles | no_second | 12 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 1.5B | control unwrapped | no_link | 12 | 10 | 1 | 3 | 2 | 5 | 3 | 0 |
| 1.5B | control unwrapped | no_first | 12 | 11 | 2 | 2 | 1 | 5 | 2 | 0 |
| 1.5B | control unwrapped | no_second | 12 | 12 | 1 | 0 | 1 | 5 | 0 | 0 |
| 3B | control direct | no_link | 12 | 12 | 5 | 1 | 0 | 7 | 1 | 3 |
| 3B | control direct | no_first | 12 | 12 | 4 | 2 | 0 | 7 | 2 | 3 |
| 3B | control direct | no_second | 12 | 12 | 8 | 0 | 0 | 7 | 0 | 4 |
| 3B | control roles | no_link | 12 | 9 | 0 | 2 | 0 | 4 | 1 | 0 |
| 3B | control roles | no_first | 12 | 8 | 0 | 2 | 2 | 4 | 1 | 0 |
| 3B | control roles | no_second | 12 | 10 | 0 | 0 | 1 | 4 | 0 | 0 |
| 3B | control unwrapped | no_link | 12 | 9 | 0 | 2 | 0 | 4 | 1 | 0 |
| 3B | control unwrapped | no_first | 12 | 8 | 0 | 2 | 2 | 4 | 1 | 0 |
| 3B | control unwrapped | no_second | 12 | 10 | 0 | 0 | 1 | 4 | 0 | 0 |
| 1.5B | bm25 | no_link | 11 | 11 | 0 | 3 | 0 | 6 | 3 | 0 |
| 1.5B | bm25 | no_first | 11 | 11 | 1 | 3 | 1 | 6 | 3 | 1 |
| 1.5B | bm25 | no_second | 11 | 11 | 6 | 0 | 1 | 6 | 0 | 4 |
| 1.5B | graph_fusion | no_link | 11 | 11 | 1 | 3 | 0 | 5 | 3 | 1 |
| 1.5B | graph_fusion | no_first | 11 | 11 | 1 | 3 | 0 | 5 | 3 | 1 |
| 1.5B | graph_fusion | no_second | 11 | 11 | 6 | 0 | 0 | 5 | 0 | 3 |
| 1.5B | focus | no_first | 4 | 4 | 0 | 3 | 1 | 4 | 3 | 0 |
| 1.5B | focus | no_second | 4 | 4 | 1 | 0 | 0 | 4 | 0 | 1 |
| 3B | bm25 | no_link | 11 | 11 | 3 | 5 | 0 | 9 | 5 | 2 |
| 3B | bm25 | no_first | 11 | 11 | 4 | 5 | 2 | 9 | 4 | 3 |
| 3B | bm25 | no_second | 11 | 11 | 6 | 0 | 1 | 9 | 0 | 5 |
| 3B | graph_fusion | no_link | 11 | 11 | 5 | 4 | 0 | 8 | 4 | 4 |
| 3B | graph_fusion | no_first | 11 | 11 | 3 | 5 | 2 | 8 | 5 | 3 |
| 3B | graph_fusion | no_second | 11 | 11 | 5 | 0 | 1 | 8 | 0 | 4 |
| 3B | focus | no_first | 4 | 4 | 3 | 1 | 1 | 1 | 1 | 0 |
| 3B | focus | no_second | 4 | 4 | 3 | 0 | 0 | 1 | 0 | 1 |

## Exploratory check for incomplete answers and row preference

Token match requires a word or numeral unique to one candidate and none unique to the other. A fixed row means the same lookup sentence position was selected in every combination. These checks use direct responses only. Each count uses 12 questions.

| Size | Four exact | Four by token | Fixed row, exact | Fixed row, token | Fixed row IDs by token |
|:--|--:|--:|--:|--:|--:|
| 1.5B | 0 | 0 | 3 | 7 | a17, a23, b05, b11, b23, c17, c23 |
| 3B | 1 | 1 | 4 | 5 | a11, b05, b23, c05, c17 |

## Direct answers in the controlled crossover

Base and both should give the first reference. Link and map should give the second. The final column checks all four texts, independently of the citations.

| Size | ID | References | Base | Link | Map | Both | All four |
|:--|--:|--:|--:|--:|--:|--:|--:|
| 1.5B | a05 | Juniper shed / Alder shed | Juniper shed [1] | Juniper shed [1] | Alder shed [1] | Juniper shed [1] | False |
| 1.5B | a11 | Willow locker / Sedge locker | Sedge | Sedge | Sedge | Willow | False |
| 1.5B | a17 | copper binder / slate binder | slate binder [2] | slate binder [2] | copper binder [1] | copper binder [1] | False |
| 1.5B | a23 | contact bench / finishing bench | contact bench [5] | contact bench [5] | The finishing bench should receive the Quarry Finch intake card for uneven wear on a charging shoe. [4] | The finishing bench should receive the Quarry Finch intake card for uneven wear on a charging shoe. [4] | False |
| 1.5B | b05 | dispatch supervisor / routing manager | routing manager [2] | routing manager [2] | dispatch supervisor [2] | dispatch supervisor [2] | False |
| 1.5B | b11 | 12 workers / 28 workers | 12 | 12 | 28 [3] | 28 [3] | False |
| 1.5B | b17 | watch journal / shift diary | Coastal rotation [5] | Coastal rotation [5] | Coastal rotation [5] | Coastal rotation [5] | False |
| 1.5B | b23 | 90 minutes / 45 minutes | 90 minutes [3] | 90 minutes [4] | 45 minutes [3] | 45 minutes [4] | False |
| 1.5B | c05 | charcoal felt / linen tape | Charcoal felt [4] | Charcoal felt [4] | linen tape [4] | Charcoal felt [4] | False |
| 1.5B | c11 | cork wedges / rubber blocks | cork wedges [2] | rubber blocks [2] | rubber blocks [2] | rubber blocks [2] | False |
| 1.5B | c17 | sapphire guide / ceramic guide | sapphire [3] | sapphire [3] | ceramic [3] | ceramic [3] | False |
| 1.5B | c23 | green filter / red filter | A red filter under the stage of the Cypress microscope improves contrast in pale fibers. | A red filter under the stage of the Cypress microscope improves contrast in pale fibers. | A green filter under the stage of the Cypress microscope improves contrast in pale fibers. | A green filter under the stage of the Cypress microscope improves contrast in pale fibers. | False |
| 3B | a05 | Juniper shed / Alder shed | Juniper shed [4] [1] | UNKNOWN | Alder shed [4] [1] | Alder shed [4] [1] | False |
| 3B | a11 | Willow locker / Sedge locker | Willow locker [3] [4] | Willow locker [3] [4] | Sedge locker [3] [4] | Sedge locker [3] [4] | False |
| 3B | a17 | copper binder / slate binder | copper binder [1] | copper binder [1] [2] | cable car weather log [2] [1] | copper binder [1] [2] | False |
| 3B | a23 | contact bench / finishing bench | contact bench [5] | contact bench [4] [5] | contact bench [5] | contact bench [4] [5] | False |
| 3B | b05 | dispatch supervisor / routing manager | routing manager [3] [2] | routing manager [3] [2] | dispatch supervisor [3] [2] | dispatch supervisor [3] [2] | False |
| 3B | b11 | 12 workers / 28 workers | 12 | 28 | 28 | 28 | False |
| 3B | b17 | watch journal / shift diary | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | False |
| 3B | b23 | 90 minutes / 45 minutes | 90 minutes [4] | 90 minutes [4] | 45 minutes | 45 minutes | False |
| 3B | c05 | charcoal felt / linen tape | linen tape [1] [3] | linen tape [3] [1] | charcoal felt [3] [1] | charcoal felt [3] [1] | False |
| 3B | c11 | cork wedges / rubber blocks | cork wedges [2] [5] | cork wedges [2] | cork wedges [3] [5] | cork wedges [3] [5] | False |
| 3B | c17 | sapphire guide / ceramic guide | ceramic [4] [2] | ceramic [4] [2] | sapphire guide [2] | sapphire guide [2] | False |
| 3B | c23 | green filter / red filter | green filter [4] [3] | red filter [4] | red filter [4] [3] | green filter [4] | True |
