# Experiment 6 · Does the answer follow both sources?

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
