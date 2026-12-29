# What changes when the reader selects its evidence first?

Paired offline follow-up on the original 72 synthetic questions. Each of the 144 contexts preserves all five original note IDs, their order and their contents. Both arms use the pinned 4-bit Qwen2.5 1.5B Instruct. The intervention adds a separate sentence selector. The final reader gets only selected sentences, note titles and original ranks.

## Paired results on visible notes

Direct uses all five notes. Strict uses only the passages accepted by the original parser. A note is visible if the final reader saw at least one of its sentences. A citation to a hidden note earns no credit, even if its rank happens to match the reference.

| Search | Reader input | Text /60 | All required notes cited /60 | Exact set /60 | Joint /60 | Citation precision | Abstain /12 |
|---|---|---:|---:|---:|---:|---:|---:|
| bm25 | direct | 26 | 22 | 22 | 14 | 29/36 | 7 |
| bm25 | strict | 9 | 13 | 12 | 8 | 15/25 | 8 |
| graph_fusion | direct | 26 | 22 | 22 | 16 | 27/32 | 8 |
| graph_fusion | strict | 10 | 14 | 14 | 7 | 17/31 | 7 |

Completeness requires every reference note to be visible and cited. Exact set also rejects all extra or invalid citations. Joint requires an exact set and normalized text match. Citation precision divides visible reference citations by all parsed citations on the 60 answerable questions, counting each note once per response. Abstention uses the other 12 questions. Full sentence coverage is a separate, stricter check on the selected passages.

**bm25.** 2 new passes and 8 regressions. Paired change -10.0 percentage points (95% project bootstrap interval -23.3 to +3.3). The direct replay reproduced 72/72 raw responses. Median reader time was 467.7 ms direct and 753.1 ms staged. 5/60 passed the joint check with full sentence coverage.

**graph_fusion.** 4 new passes and 13 regressions. Paired change -15.0 percentage points (95% project bootstrap interval -30.0 to +0.0). The direct replay reproduced 72/72 raw responses. Median reader time was 470.6 ms direct and 756.4 ms staged. 5/60 passed the joint check with full sentence coverage.

## Legacy rank scoring

The original scorer resolves ranks against the full top five. It can credit a reference that the reader never saw. If the selection is empty, even a citation to the correct rank earns no credit under the visible-note check.

| Search | Parser | Legacy complete /60 | Legacy exact /60 | Visible exact /60 | Legacy joint /60 | Hidden or invalid citations, responses /60 |
|---|---|---:|---:|---:|---:|---:|
| bm25 | strict | 18 | 17 | 12 | 8 | 9 |
| bm25 | relaxed | 20 | 19 | 19 | 10 | 3 |
| graph_fusion | strict | 23 | 22 | 14 | 7 | 13 |
| graph_fusion | relaxed | 23 | 23 | 23 | 12 | 3 |

## Sentence extraction

One independently prepared, AI-assisted reference set per question. A sentence is a verbatim span from a note body. The note title is retained as context. Eight single-note items require two sentences to preserve context, including b01 and b19 where a shorter reading is plausible. Coverage allows extra sentences. Exact match does not. Counts exclude the abstention items.

| Search | Full context | All required sentences | Exact sentence set | Hits / selected | Hits / 80 required | Joint passes given full extraction |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 57/60 | 14/60 | 14/60 | 25/46 | 25/80 | 5/14 |
| graph_fusion | 59/60 | 15/60 | 15/60 | 26/39 | 26/80 | 5/15 |

## Where does the chain break?

Assign one first mismatch to each answerable case. Failure to include a labeled sentence does not establish that no other passage could suffice. A wrong strict answer may be a formatting difference.

| Search | Retrieval gap | Extraction gap despite complete context | Text mismatch after coverage | Correct text, wrong source set after coverage | All pass |
|---|---:|---:|---:|---:|---:|
| bm25 | 3 | 43 | 9 | 0 | 5 |
| graph_fusion | 1 | 44 | 10 | 0 | 5 |

## Label-assisted diagnostic

Only answerable questions with all required notes in the fixed top five qualify. The control supplies the reference sentences to the same reader. It uses labels, is not a deployable result and does not guarantee optimal generation.

| Search | Eligible | Direct both | Staged both | Reference text | Reference sources | Reference both |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 57 | 14 | 8 | 35 | 34 | 26 |
| graph_fusion | 59 | 16 | 7 | 35 | 36 | 25 |

## Parser sensitivity on visible notes

The preselected strict parser accepts bracketed letters or UNKNOWN. After inspecting raw outputs, a second parser kept recognized bracketed letters even when accompanied by prose and accepted one bare capital letter. Only changed selections required another reader call. This is an exploratory check. The primary scores above retain all original failures.

| Search | Reader input | Text /60 | All required notes cited /60 | Exact set /60 | Joint /60 | Citation precision | Abstain /12 |
|---|---|---:|---:|---:|---:|---:|---:|
| bm25 | relaxed | 11 | 20 | 19 | 10 | 22/26 | 8 |
| graph_fusion | relaxed | 16 | 23 | 23 | 12 | 27/31 | 8 |

- bm25 selected multiple sentences in 0/72 strict runs. Relaxing the parser changed 13/72 inputs and yielded full sentence coverage on 18/60 answerable questions.
- graph_fusion selected multiple sentences in 0/72 strict runs. Relaxing the parser changed 22/72 inputs and yielded full sentence coverage on 22/60 answerable questions.

## Offline fallback simulation

This post-hoc simulation reuses the direct answer on format errors or unknown letters, returns uncited UNKNOWN when the selector abstains and keeps the strict response otherwise. Routing uses only the selector status. It requires no new generation and provides no latency measurement.

| Search | Reader input | Text /60 | All required notes cited /60 | Exact set /60 | Joint /60 | Citation precision | Abstain /12 |
|---|---|---:|---:|---:|---:|---:|---:|
| bm25 | fallback | 13 | 18 | 17 | 11 | 20/26 | 10 |
| graph_fusion | fallback | 21 | 23 | 23 | 15 | 26/31 | 10 |

## Original ten hybrid cases with a text match and a citation error

Four originally cited one of two notes. The raw responses use the original one-based ranks. A dot in a sentence ID separates the note ID and one-based sentence index.

| Case | Citation error | Required sentences | Selected sentences | Direct | Staged | With labeled passages |
|---|---|---|---|---|---|---|
| a03 | none | A03.2 | A03.2 | blue folio | blue folio [1] | blue folio [1] |
| a05 | partial | A01.3, A02.1 | A01.2 | Juniper shed [1] | UNKNOWN | Juniper shed [5] |
| a17 | partial | A11.2, A12.1 | A11.2 | Copper binder [3] | Thistle Shelf [1] | Copper binder [3] |
| b22 | none | B18.1 | — | 14 | [1] 1000 | 14 [1] |
| b23 | wrong | B17.1, B19.1 | — | 90 minutes [3] | UNKNOWN | 90 minutes [2] |
| c02 | none | C01.3 | — | Lighthouse | UNKNOWN | Lighthouse [1] |
| c05 | partial | C01.4, C02.1 | C02.1 | Charcoal felt [4] | charcoal felt [1] | Charcoal felt [4] |
| c08 | none | C06.1 | C06.1 | star fracture | star fracture [1] | star fracture [1] |
| c10 | none | C10.1 | C08.2 | Directional horns | UNKNOWN | Directional horns [2] |
| c11 | partial | C06.3, C07.2 | C07.2 | cork wedges [1] | cork wedges [1] | cork wedges [1] |

## How to read these results

- Original text normalization ignores case and punctuation. Number words and digits still differ. A citation is a note ID resolved from its rank. The scorer never fills in missing citations.
- The selector returns bracketed letters mapped to sentences. Invalid output is logged and supplies no notes. The second call still runs. Selected passages stay in the original order.
- The first 12 saved rows of a preliminary, interrupted run omitted titles. Those rows were excluded and the experiment restarted from the first question with titles throughout.
- Selection and final generation share a greedy model but have separate prompts. The diagnostic uses the same final prompt. No reader sees expected answer strings as labels.
- Comparisons use the original direct logs. The fresh replay checks drift and supplies the direct timing. Reader time includes prompt formatting and generation, excluding retrieval and model loading.
- The paired interval uses 5,000 resamples of the 12 six-question projects, seed 71. The two retrieval conditions share questions. No independent test set or human adjudication was used.

[Raw runs](run.json) · [Reparse run](sensitivity.json) · [Reference sentences](sentences.json) · [Diagnostic](diagnostic.json) · [Summary and changed case IDs](metrics.json) · [Direct answers](../answers.json)
