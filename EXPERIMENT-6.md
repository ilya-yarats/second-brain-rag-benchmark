# Experiment 6 · Does the answer follow both sources?

**The two notes played different roles in the answers.** Changing just the connecting fact changed the direct answer on 1/12 questions with 1.5B and 3/12 with 3B. Swapping the two possible answers in the lookup changed it on 10/12 and 9/12. Each model got both sides of the first edit right just once. The 3B run has one clear case of the answer following both edits even as it omitted a citation every time.

[All scores and raw comparisons](results/bridge/REPORT.md) · [Offline viewer in Russian](results/bridge/review.html) · [Case IDs and counts](results/bridge/metrics.json)

## What happened

### Could an uncited note still matter?

On **c23**, the first note marked the microscope as Juniper or Cypress. The second listed the filter for each microscope. The following are direct 3B outputs. The two required notes were [1] and [4]. Note [3] concerned an expired lending agreement.

| Microscope in [1] | Filter for Juniper / Cypress in [4] | Expected | Raw response |
|:--|:--|:--|:--|
| Juniper | Green / red | green filter | green filter [4] [3] |
| Cypress | Green / red | red filter | red filter [4] |
| Juniper | Red / green | red filter | red filter [4] [3] |
| Cypress | Red / green | green filter | green filter [4] |

The choice followed both edits. The model never cited [1]. Deleting the connecting sentence produced a clean UNKNOWN. Removing its whole note instead produced `green filter [4] [5]`. Removing the filter table elicited `UNKNOWN [1] [5]`, which fails the uncited refusal check. This case supports sensitivity to both facts and shows that a correct answer under substitutions need not lead to a reliable refusal.

The reverse happened on **a17**. After the code changed to Glass in the five-note control, 3B gave `copper binder [1] [2]`. Both IDs were correct. Glass required the slate binder.

### Main comparison

| Direct response on constructed evidence | 1.5B | 3B |
|:--|--:|--:|
| All four answer texts correct | 0/12 | 1/12 |
| All four with exact source sets | 0/12 | 0/12 |
| Both answers correct before and after changing the link from base | 1/12 | 1/12 |
| Both correct before and after swapping the lookup from base | 4/12 | 4/12 |
| Answer changed after changing only the weekday | 0/12 | 0/12 |
| Clean refusal after deleting just the connecting sentence | 1/12 | 5/12 |
| Clean refusal after deleting the connecting note | 2/12 | 4/12 |
| Clean refusal after deleting the lookup | 6/12 | 8/12 |
| Answer text matched across the four combinations | 16/48 | 21/48 |
| Both required sources cited | 0/48 | 7/48 |
| Text and exact source set matched | 0/48 | 4/48 |

The 48 answers come from 12 repeated questions per model. The 590 stored replies include both sizes, the original retrieval, four selected questions, interventions, prompt formats and controls. All 56 historical baselines matched the earlier raw responses exactly, including 24 five-note and four selected two-passage answers per size. The independent check rebuilt each of the 295 distinct prompts from the data and rescored all 590 outputs.

On the original Hybrid retrieval, 1.5B and 3B initially matched 5/11 and 8/11 eligible answers. After removing the connecting note, 3 of those 5 and 5 of those 8 still returned the old answer. Removing the lookup left zero old matches for either size. In the controlled comparison, 4/5 and 2/7 initially correct answers persisted after removing the connecting note. Some original contexts offer incidental clues, so the two comparisons stay separate.

### Four cases from the earlier discussion

In [Experiment 3](EXPERIMENT-3.md#with-both-reference-passages-supplied) the 1.5B step responses on these four contained the correct answer but just one step each inside Markdown and an array. This time we returned to the direct prompt for the same two passages. Removing the connecting note left three exact answers and one shortened answer (*copper*). On c05 the remaining response even cited a rank no longer shown. For a17, changing a single word, *Veil* to *Glass*, left `Copper binder [3]` unchanged. The original reference sentence already contained both alternatives. The specially constructed five-note case above is a separate test.

### A number can be in the source and belong to a different rule

In **b23**, the table listed 90 minutes for thistle and 45 for clover. Moving the recovery drills to clover left both direct answers at `90 minutes [4]`. The cited note indeed contained 90 minutes. A span check alone cannot tell which environment the question concerns.

On the four core combinations the strict structured prompt yielded 4/48 parseable outputs for 1.5B and 32/48 for 3B, counting bare UNKNOWN. Full claim, role and source verification passed 0/48 and 1/48. The one 3B pass was a05 with both edits. The strict numbers reflect substantial format failures.

Removing a Markdown fence and optional one-item array made all 48 smaller-reader outputs parseable. In b23 the answers now read 90, 45, 45, 90 minutes with both IDs in the right roles each time. All four named *Mossrelay restore isolation* as the link. This is a note title. The needed connecting term was *thistle enclave* or *clover enclave*. This is an exploratory reading of the same outputs. No model was rerun to fix formatting.

### Interpretation and limits

Both sizes changed answers more often when the lookup changed. An exploratory check found the output followed the same printed row across all four combinations on 3/12 and 4/12 cases with exact strings, or 7/12 and 5/12 with partial token matches. Accepting those token matches left the primary counts at 0 and 1. Word order or a preference for a particular key could produce this pattern. A separate test could reverse the two whole rows while preserving both facts to distinguish those possibilities.

Only a small set of synthetic development questions was tested. The lookup wording and positions are controlled, and exact matching can reject reasonable paraphrases. One irrelevant edit tests only one form of stability. Neither a citation nor a swap alone establishes internal reasoning. These results concern the two pinned readers and prompts here.

## Plan before decoding

Starting revision `d8816c0`. This local study tests how a reader responds to changes in the evidence. A complete pattern supports behavioral dependence under these interventions. It cannot establish what happened internally during a particular answer. The 12 questions are reused development cases. No result is an estimate for arbitrary user questions.

### Three separate comparisons

1. **Original retrieval.** Use exactly the five saved notes in their original order for each of 12 two-source questions under BM25 and Hybrid. Compare the direct responses with the raw direct run in Experiment 3. In a23 both searches missed the second source. Keep that baseline and report it as missing evidence. Only the other 11 questions per search qualify for the following three interventions. Remove just the sentence establishing the intermediate fact, the entire note containing it, or the entire note containing the final fact. Preserve the ranks of surviving notes. Treat these removals as missing explicit evidence. Titles, distractors, complementary rules and a single plausible answer can still offer clues. Count clean refusals and returns of the old answer separately.
2. **Four selected cases.** Reproduce the two supplied Hybrid reference passages from Experiment 2 on a05, a17, c05 and c11. Compare the direct baseline against Experiment 3's diagnostic on both sizes. Withhold each source separately. On a17 the original second passage maps two codes. Change only Veil to Glass in the first sentence, keeping the second passage byte-identical. The reference should change from copper binder to slate binder. These handpicked, privileged contexts cannot measure overall citation accuracy.
3. **Controlled crossover, primary.** Build a symmetric alternative for all 12 questions using [the edit key](data/bridge_edits.json). Keep the original question, the first source's original linking sentence and title, two equally worded alternatives under one lookup title, and three unchanged distractors from the Hybrid top five. Constructed a23 now includes its missing lookup and the first three distractors. This is a separate test with new contexts. The two source ranks vary across questions, remaining fixed within a question. Alternate the original key's position in the table. Neither candidate occurs outside the table, and only the selected key occurs in both notes.

| Arm | Linking note | Lookup note | Expected |
|:--|:--|:--|:--|
| base | Original key | Original mapping | Original answer |
| link | Other key | Original mapping | Alternative |
| map | Original key | Exchange the two answers | Alternative |
| both | Other key | Exchange the two answers | Original answer |
| sham | Original key, Tuesday changed to Wednesday | Original mapping | Original answer |
| no_link | Only the filing day remains | Original mapping | UNKNOWN |
| no_first | Removed | Original mapping | UNKNOWN |
| no_second | Original key | Removed | UNKNOWN |

### Endpoints and constraints

The primary result per size is the number of **direct** cases matching all four normalized answer strings (base, link, map, both) out of 12. Also count complete pairs in each direction, four correct answers with exact source sets, agreement on the irrelevant edit, and uncited UNKNOWN after each deletion. Report strict successes, raw replies and the cases underlying the counts. For single edits, distinguish any change, staying with the old answer and reaching the correct alternative. Separately count old answers retained after deletion among previously correct cases. Do not pool across readers, searches or contexts.

Use the same local, pinned 4-bit Qwen2.5 Instruct readers, greedy decoding and seed 0. Direct keeps the original instruction, examples and 32-token budget. The controlled set also gets a two-role JSON instruction and 96 tokens. It requests the connecting phrase and its source, then the answer and its source, or bare UNKNOWN. Verify integer IDs against displayed ranks in Python. Score citation set equality, role order, the connecting phrase and its occurrence in both notes, and the answer in the matching lookup row. Check the answer span in a cited body separately, including on numeric questions. The role instruction changes format, budget and task cues together. It is a prompt with validation, without constrained decoding or automatic repair. Report a separate sensitivity check removing one Markdown fence or singleton array as in Experiment 3. Keep malformed responses in all primary denominators.

No evidence selector runs between the intervention and the reader. Verify exact prompt construction, support availability and rank preservation offline. No labels, expected answer counts, role assignments, edit names or score data are supplied to the reader. Record raw traces and prompt fingerprints. Freeze plan and inputs before inference. No tuning, filtering failures or reruns based on outcomes. Compare against the stored baselines, check scoring independently, run the offline tests and package only synthetic inputs and results. No changes to the default reader or earlier scores. Reverting the local study commits rolls back this experiment.

### Additional checks prompted by the first 1.5B outputs

Some responses contain only part of a name or quantity, for example *copper* or *12*. The main exact check remains unchanged. In a separate direct-answer diagnostic, label a choice only if the response contains a token unique to one of the two candidate answers and none unique to the other. Shared words such as *metres* or *binder* cannot decide a choice. This lenient check can accept incomplete or negated answers.

Track whether the output follows the same printed row of the lookup in all four combinations. Identify the row from the actual text, since the original key occurs first in six cases and second in six. A constant row means changing the link left the choice unchanged while exchanging the two answers in the lookup changed it. This describes output behavior, without identifying a mental strategy. Report complete strings and the separate token-based reading.

## Reproduce

Use Python 3.11 or later in the repository root. The offline check reconstructs each prompt, compares its fingerprint with the saved trace, checks the historical baselines, and regenerates the metrics, report and viewer in memory for byte comparison. The regression tests also pin the two saved logs.

```bash
python3 -m unittest -q tests.test_bridge tests.test_bridge_view
python3 bridge_score.py --check
```

For a fresh run use the [local MLX setup](EXPERIMENT-3.md#reproduce) with both pinned readers already cached on Apple silicon. The following commands verify the cache offline and write to a fresh directory. Greedy decoding can differ across runtimes or devices. The check in that directory tests consistency with its own raw replies. Compare its logs with the saved ones separately.

```bash
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 1.5B 3B; do
  python bridge_run.py --models models --size "$size" --out "$OUT"
done
python bridge_score.py --folder "$OUT"
python bridge_score.py --folder "$OUT" --check
for size in 1.5B 3B; do
  cmp "$OUT/$size.json" "results/bridge/$size.json"
done
```
