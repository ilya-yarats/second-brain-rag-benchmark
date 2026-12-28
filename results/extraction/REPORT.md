# What changes when the reader selects its evidence first?

Paired offline follow-up on the original 72 synthetic questions. Each of the 144 contexts preserves all five original note IDs, their order and their contents. Both arms use the pinned 4-bit Qwen2.5 1.5B Instruct. The intervention adds a separate sentence selector. The final reader gets only selected sentences, note titles and original ranks.

## Paired results

Results use the original normalized text and exact note-set scorer. Twelve unanswerable questions are scored separately. Each cell shows direct → two-stage under one retriever.

| Search | Text /60 | Sources /60 | Both /60 | Correct abstentions /12 | Median reader time, ms |
|---|---:|---:|---:|---:|---:|
| bm25 | 26 → 9 | 22 → 17 | 14 → 8 | 7 → 8 | 467.7 → 753.1 |
| graph_fusion | 26 → 10 | 22 → 22 | 16 → 7 | 8 → 7 | 470.6 → 756.4 |

**bm25.** 2 new passes and 8 regressions. Paired change -10.0 percentage points (95% project bootstrap interval -23.3 to +3.3). The direct replay reproduced 72/72 raw responses. Citations to unshown notes occurred in 12 staged responses. 5/60 passed both the legacy test and full sentence coverage.

**graph_fusion.** 4 new passes and 13 regressions. Paired change -15.0 percentage points (95% project bootstrap interval -30.0 to +0.0). The direct replay reproduced 72/72 raw responses. Citations to unshown notes occurred in 17 staged responses. 5/60 passed both the legacy test and full sentence coverage.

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

## Format sensitivity and unseen citations

The preselected strict parser accepts bracketed letters or UNKNOWN. No valid strict output selected more than one sentence. After inspecting raw outputs, a second parser kept recognized bracketed letters even when accompanied by prose and accepted one bare capital letter. Only changed selections required another reader call. This is an exploratory check. The primary scores above retain all original failures.

| Search | Reparsed /72 | Full extraction /60 | Joint /60 | Clean abstention /12 |
|---|---:|---:|---:|---:|
| bm25 | 13 | 18 | 10 | 8 |
| graph_fusion | 22 | 22 | 12 | 8 |

The original scorer maps any cited index to the corresponding note in the original top five. A rank can accidentally be correct even if the staged reader never saw that note. Requiring all cited notes to be shown gives these strict two-stage scores.

- bm25 has 12/60 exact sets of visible notes and 8/60 exact answers with matching visible notes.
- graph_fusion has 14/60 exact sets of visible notes and 7/60 exact answers with matching visible notes.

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
