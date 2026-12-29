# Which citations survive verification?

[Protocol](../../EXPERIMENT-3.md) · [Offline comparison](review.html) · [Counts and paired differences](metrics.json) · [1.5B traces](1.5B.json) · [3B traces](3B.json)

Additional traces for the link-first control · [1.5B](1.5B-ordered.json) · [3B](3B-ordered.json)

Each search method provides five frozen notes per question. The JSON list reports all sources together. JSON steps asks for a verbatim fact and its source for each part of the answer. Both JSON prompts have the same token budget. No output is repaired.

## Primary comparison · 12 two-source questions

Joint requires a normalized answer match and exactly the reference note IDs. Gains and losses compare steps with the JSON list on the same questions. Quoted joint also requires every submitted quote to occur in its assigned visible note. Parsed counts only check the JSON schema. A wrong source ID can pass that check.

| Search | Size | List parsed | Steps parsed | Direct joint | List joint | Steps joint | Quoted joint | Gains | Losses |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Hybrid | 1.5B | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| BM25 | 3B | 12 | 4 | 5 | 5 | 1 | 0 | 0 | 4 |
| Hybrid | 3B | 10 | 4 | 1 | 4 | 1 | 0 | 1 | 4 |

## Full context · 60 answerable and 12 unanswerable

Only abstention uses the 12 questions with no answer. Text is scored independently. All cited requires every reference note. Exact set also rejects extras. Invalid format and ID counts use all 72 cases. Output errors stay in the denominators.

| Search | Size | Output | Text | All cited | Exact set | Joint | Abstain | Format errors | Bad IDs |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Direct | 26 | 22 | 22 | 14 | 7 | 0 | 0 |
| BM25 | 1.5B | JSON list | 6 | 12 | 10 | 3 | 0 | 47 | 0 |
| BM25 | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 70 | 0 |
| Hybrid | 1.5B | Direct | 26 | 22 | 22 | 16 | 8 | 0 | 0 |
| Hybrid | 1.5B | JSON list | 9 | 14 | 10 | 5 | 0 | 48 | 0 |
| Hybrid | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 71 | 0 |
| BM25 | 3B | Direct | 32 | 25 | 15 | 13 | 10 | 0 | 0 |
| BM25 | 3B | JSON list | 30 | 47 | 44 | 24 | 0 | 4 | 0 |
| BM25 | 3B | JSON steps | 14 | 22 | 19 | 12 | 6 | 34 | 0 |
| Hybrid | 3B | Direct | 29 | 24 | 13 | 10 | 9 | 0 | 0 |
| Hybrid | 3B | JSON list | 29 | 49 | 42 | 23 | 1 | 5 | 0 |
| Hybrid | 3B | JSON steps | 17 | 23 | 18 | 10 | 6 | 32 | 0 |

### Why the strict parser rejected output

Counts use all 72 responses. Each rejected response contributes its first failure. Unreadable JSON includes surrounding Markdown. A bracketed source inside the answer also violates the schema. No source IDs are inferred from rejected responses.

| Search | Size | Output | First error |
|:--|--:|--:|--:|
| BM25 | 1.5B | JSON list | Expected an integer source ID (1), Unreadable JSON (46) |
| BM25 | 1.5B | JSON steps | Unreadable JSON (70) |
| Hybrid | 1.5B | JSON list | Unreadable JSON (48) |
| Hybrid | 1.5B | JSON steps | Unreadable JSON (71) |
| BM25 | 3B | JSON list | Unreadable JSON (4) |
| BM25 | 3B | JSON steps | Expected an integer source ID (13), Invalid step (1), Missing claim (1), Unreadable JSON (19) |
| Hybrid | 3B | JSON list | Invalid answer field (2), Unreadable JSON (3) |
| Hybrid | 3B | JSON steps | Expected an integer source ID (11), Invalid answer field (1), Unreadable JSON (20) |

## Check the evidence attached to each step

Claims count parsed steps on answerable questions. Each quote must occur in the assigned note for quoted joint. The final two columns each add a different check. Single-sentence requires every quote to fit inside one reference sentence. Full copy requires every reference sentence to appear in full in a quote from the right note, including punctuation. A short quote can pass the first test and miss evidence. A quote spanning two sentences can pass the second test alone. Neither check proves entailment. Unwrapping is exploratory.

| Search | Size | Output | Claims | In assigned note | In one reference sentence | Quoted joint /60 | Single-sentence joint /60 | Full copy joint /60 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | JSON steps | 1 | 1 | 0 | 0 | 0 | 0 |
| BM25 | 1.5B | Steps (unwrapped) | 70 | 54 | 41 | 23 | 21 | 19 |
| Hybrid | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 0 |
| Hybrid | 1.5B | Steps (unwrapped) | 75 | 58 | 42 | 24 | 21 | 21 |
| BM25 | 3B | JSON steps | 45 | 28 | 15 | 7 | 2 | 6 |
| BM25 | 3B | Steps (unwrapped) | 45 | 28 | 15 | 7 | 2 | 6 |
| Hybrid | 3B | JSON steps | 42 | 25 | 14 | 5 | 3 | 2 |
| Hybrid | 3B | Steps (unwrapped) | 42 | 25 | 14 | 5 | 3 | 2 |

## Post-hoc format sensitivity

The primary parser requires one bare JSON object. After observing wrapped outputs, a secondary parser removes one outer Markdown code fence and unwraps a one-element array. It never fills a missing field, changes an ID or generates a new response. These rows reuse the original answers. Format errors count all 72 questions. UNKNOWN with a citation fails abstention even when the answer text is correct.

| Search | Size | Output | Format errors | Text /60 | All cited /60 | Exact set /60 | Joint /60 | Abstain /12 | Cited UNKNOWN /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | List (unwrapped) | 1 | 33 | 42 | 35 | 20 | 0 | 2 |
| BM25 | 1.5B | Steps (unwrapped) | 0 | 34 | 41 | 38 | 24 | 0 | 4 |
| Hybrid | 1.5B | List (unwrapped) | 0 | 33 | 47 | 39 | 23 | 0 | 2 |
| Hybrid | 1.5B | Steps (unwrapped) | 0 | 33 | 44 | 41 | 24 | 0 | 6 |
| BM25 | 3B | List (unwrapped) | 4 | 30 | 47 | 44 | 24 | 0 | 3 |
| BM25 | 3B | Steps (unwrapped) | 34 | 14 | 22 | 19 | 12 | 6 | 0 |
| Hybrid | 3B | List (unwrapped) | 5 | 29 | 49 | 42 | 23 | 1 | 3 |
| Hybrid | 3B | Steps (unwrapped) | 32 | 17 | 23 | 18 | 10 | 6 | 2 |

### Two-source questions with all five notes shown

Each cell uses all 12 questions, including the case with a missing source. Both cited permits extras. The exact set excludes them.

| Search | Size | Output | Parsed | Text | Both cited | Exact set | Joint | Quoted joint |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Direct | 12 | 6 | 0 | 0 | 0 | — |
| BM25 | 1.5B | JSON list | 2 | 1 | 0 | 0 | 0 | — |
| BM25 | 1.5B | List (unwrapped) | 12 | 7 | 0 | 0 | 0 | — |
| BM25 | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 0 |
| BM25 | 1.5B | Steps (unwrapped) | 12 | 7 | 1 | 1 | 0 | 0 |
| Hybrid | 1.5B | Direct | 12 | 5 | 0 | 0 | 0 | — |
| Hybrid | 1.5B | JSON list | 1 | 1 | 0 | 0 | 0 | — |
| Hybrid | 1.5B | List (unwrapped) | 12 | 6 | 1 | 1 | 1 | — |
| Hybrid | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 0 |
| Hybrid | 1.5B | Steps (unwrapped) | 12 | 6 | 1 | 1 | 0 | 0 |
| BM25 | 3B | Direct | 12 | 9 | 5 | 5 | 5 | — |
| BM25 | 3B | JSON list | 12 | 7 | 5 | 5 | 5 | — |
| BM25 | 3B | List (unwrapped) | 12 | 7 | 5 | 5 | 5 | — |
| BM25 | 3B | JSON steps | 4 | 1 | 1 | 1 | 1 | 0 |
| BM25 | 3B | Steps (unwrapped) | 4 | 1 | 1 | 1 | 1 | 0 |
| Hybrid | 3B | Direct | 12 | 8 | 2 | 2 | 1 | — |
| Hybrid | 3B | JSON list | 10 | 7 | 6 | 5 | 4 | — |
| Hybrid | 3B | List (unwrapped) | 10 | 7 | 6 | 5 | 4 | — |
| Hybrid | 3B | JSON steps | 4 | 4 | 2 | 1 | 1 | 0 |
| Hybrid | 3B | Steps (unwrapped) | 4 | 4 | 2 | 1 | 1 | 0 |

## Post-hoc control · ask for the link first without JSON

One instruction changes. Cite the source identifying the link first, then the source giving the final fact. Both arms retain the same direct examples and 32-token budget. Correct order requires exactly those two ranks, once each, in their assigned roles. The direct prompt never requested an order. Its order count is descriptive.

| Search | Size | Output | Text /12 | Exact set /12 | Joint /12 | Correct order /12 | Order + text /12 | Joint /48 single | Joint /60 | Abstain /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Direct | 6 | 0 | 0 | 0 | 0 | 14 | 14 | 7 |
| BM25 | 1.5B | Link first | 5 | 0 | 0 | 0 | 0 | 12 | 12 | 6 |
| Hybrid | 1.5B | Direct | 5 | 0 | 0 | 0 | 0 | 16 | 16 | 8 |
| Hybrid | 1.5B | Link first | 5 | 0 | 0 | 0 | 0 | 14 | 14 | 7 |
| BM25 | 3B | Direct | 9 | 5 | 5 | 0 | 0 | 8 | 13 | 10 |
| BM25 | 3B | Link first | 9 | 3 | 3 | 0 | 0 | 16 | 19 | 7 |
| Hybrid | 3B | Direct | 8 | 2 | 1 | 1 | 1 | 9 | 10 | 9 |
| Hybrid | 3B | Link first | 9 | 2 | 2 | 1 | 1 | 13 | 15 | 8 |

### Prompt example overlap

A post-hoc check looks for the answer text of either direct example (12 metres or cobalt blue) when absent from all five titles and bodies. Compare normalized tokens, ignoring citations. An overlap is a reason to test different examples. Its cause is unknown.

| Search | Size | Direct IDs | Link first IDs |
|:--|--:|--:|--:|
| BM25 | 1.5B | c24 | c24 |
| Hybrid | 1.5B | c24 | c24 |
| BM25 | 3B | b02, c24 | a21, b17, c01, c24 |
| Hybrid | 3B | a02, c24 | a12, a21, c01, c24 |

## Diagnostic · supply both reference passages

Only the 11 two-source questions per method with both notes retrieved qualify. The input contains only labeled sentences and their original titles and ranks. These scores use privileged evidence and are excluded from the primary results. The exploratory coverage column requires joint success and every reference sentence inside a claim with the right ID. Additional text and extra claims are allowed. Quoted joint rejects a header attached to an otherwise correct body quote.

| Search | Size | Output | Parsed | Text | All cited | Exact set | Joint | Quoted joint | Coverage joint | Order + text |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BM25 | 1.5B | Direct | 11 | 8 | 0 | 0 | 0 | — | — | 0 |
| BM25 | 1.5B | JSON list | 0 | 0 | 0 | 0 | 0 | — | — | — |
| BM25 | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| BM25 | 1.5B | List (unwrapped) | 11 | 7 | 2 | 2 | 1 | — | — | — |
| BM25 | 1.5B | Steps (unwrapped) | 11 | 7 | 1 | 1 | 1 | 1 | 1 | — |
| BM25 | 1.5B | Link first | 11 | 7 | 0 | 0 | 0 | — | — | 0 |
| Hybrid | 1.5B | Direct | 11 | 7 | 0 | 0 | 0 | — | — | 0 |
| Hybrid | 1.5B | JSON list | 0 | 0 | 0 | 0 | 0 | — | — | — |
| Hybrid | 1.5B | JSON steps | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| Hybrid | 1.5B | List (unwrapped) | 11 | 7 | 7 | 7 | 4 | — | — | — |
| Hybrid | 1.5B | Steps (unwrapped) | 11 | 7 | 1 | 1 | 1 | 1 | 1 | — |
| Hybrid | 1.5B | Link first | 11 | 7 | 0 | 0 | 0 | — | — | 0 |
| BM25 | 3B | Direct | 11 | 7 | 6 | 6 | 5 | — | — | 1 |
| BM25 | 3B | JSON list | 9 | 5 | 3 | 3 | 3 | — | — | — |
| BM25 | 3B | JSON steps | 6 | 5 | 5 | 5 | 4 | 0 | 2 | — |
| BM25 | 3B | List (unwrapped) | 9 | 5 | 3 | 3 | 3 | — | — | — |
| BM25 | 3B | Steps (unwrapped) | 6 | 5 | 5 | 5 | 4 | 0 | 2 | — |
| BM25 | 3B | Link first | 11 | 9 | 5 | 5 | 4 | — | — | 1 |
| Hybrid | 3B | Direct | 11 | 6 | 5 | 5 | 4 | — | — | 0 |
| Hybrid | 3B | JSON list | 9 | 4 | 1 | 1 | 1 | — | — | — |
| Hybrid | 3B | JSON steps | 6 | 4 | 4 | 4 | 2 | 0 | 2 | — |
| Hybrid | 3B | List (unwrapped) | 9 | 4 | 1 | 1 | 1 | — | — | — |
| Hybrid | 3B | Steps (unwrapped) | 6 | 4 | 4 | 4 | 2 | 0 | 2 | — |
| Hybrid | 3B | Link first | 11 | 9 | 6 | 6 | 5 | — | — | 0 |

### Four originally partial hybrid citations

The cells show results with the reference passages. Each lists the cited IDs, whether the answer matched, and whether the exact set matched.

| Question | Required | Size | Direct | JSON list | JSON steps | Unwrapped list | Unwrapped steps | Link first |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| a05 | A01, A02 | 1.5B | A02 · yes · no | — · no · no | — · no · no | A02 · yes · no | A02 · yes · no | A02 · yes · no |
| a05 | A01, A02 | 3B | A02 · no · no | A02 · no · no | A01, A02 · no · yes | A02 · no · no | A01, A02 · no · yes | A01, A02 · no · yes |
| a17 | A11, A12 | 1.5B | A12 · yes · no | — · no · no | — · no · no | A11, A12 · yes · yes | A12 · yes · no | A12 · yes · no |
| a17 | A11, A12 | 3B | A11, A12 · no · yes | A12 · no · no | — · no · no | A12 · no · no | — · no · no | A11, A12 · yes · yes |
| c05 | C01, C02 | 1.5B | C02 · yes · no | — · no · no | — · no · no | C01, C02 · yes · yes | C02 · yes · no | C02 · yes · no |
| c05 | C01, C02 | 3B | — · no · no | C02 · yes · no | C01, C02 · yes · yes | C02 · yes · no | C01, C02 · yes · yes | C01, C02 · yes · yes |
| c11 | C06, C07 | 1.5B | C07 · yes · no | — · no · no | — · no · no | C07 · yes · no | C07 · yes · no | C07 · yes · no |
| c11 | C06, C07 | 3B | C07 · yes · no | C06, C07 · yes · yes | — · no · no | C06, C07 · yes · yes | — · no · no | C07 · yes · no |

## Controls · original 1.5B text held fixed

These are post-processing simulations on the original 144 answers. Changing a citation can improve the score even when the rule ignores the content of the note. The two-note column makes that limitation visible.

| Search | Rule | Text /60 | Exact set /60 | Joint /60 | Joint /48 single | Joint /12 bridge | Abstain /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| BM25 | Direct | 26 | 22 | 14 | 14 | 0 | 7 |
| BM25 | Replace with [1] | 26 | 35 | 16 | 16 | 0 | 7 |
| BM25 | Fill with [1] | 26 | 36 | 18 | 18 | 0 | 7 |
| BM25 | Fill by span | 26 | 30 | 20 | 20 | 0 | 7 |
| Hybrid | Direct | 26 | 22 | 16 | 16 | 0 | 8 |
| Hybrid | Replace with [1] | 26 | 38 | 18 | 18 | 0 | 8 |
| Hybrid | Fill with [1] | 26 | 39 | 20 | 20 | 0 | 8 |
| Hybrid | Fill by span | 26 | 32 | 21 | 21 | 0 | 8 |

## Numerical answers in cited notes

For each original answer with a citation and a simple integer, look for the entire answer in at least one cited note body. Compare words and digits using the limited integer dictionary. Include unanswerable cases to catch unsupported numbers. This diagnostic never edits citations.

| Search | Checked /72 | Flagged | Flagged IDs | Flags with exact set |
|:--|--:|--:|--:|--:|
| BM25 | 14 | 3 | a22, c04, c24 | 0 |
| Hybrid | 13 | 3 | b23, c04, c24 | 0 |

In b23, Hybrid cites B15, which says seven minutes. BM25 cites B19, which contains 90 minutes. BM25 still misses the linking note B17. In a24, four bays appears in the cited note but does not establish charging power. A matching value cannot verify the whole answer.

## Replay and limitations

- BM25 reproduced 72/72 original 1.5B direct responses verbatim.
- Hybrid reproduced 72/72 original 1.5B direct responses verbatim.

The two methods reuse the same questions. Keep them separate. The JSON arms differ in output length and evidence requirements. The direct arm also uses a different format, examples and token limit. The paired intervals in metrics.json are project bootstrap estimates of changes in joint pass rate (fractions, 5,000 draws). This is a small synthetic development set with no independent holdout.
