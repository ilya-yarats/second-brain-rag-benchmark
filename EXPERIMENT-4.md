# Experiment 4 · Can a reader point to the evidence?

## How the three follow-ups fit together

The first benchmark separated finding the right notes from answering with the right sources. In the follow-up, keep retrieval fixed and look at three decisions made after retrieval.

1. [Select first](EXPERIMENT-2.md). A selector can discard evidence before the reader gets to answer. With Hybrid 1.5B, joint passes fell from 16/60 to 7/60. In four selected two-note cases, giving the reader both reference sentences restored the text but only one source was cited each time.
2. [Ask for a quote on each step](EXPERIMENT-3.md). A reader can return the right answer and note numbers but quote the headers. Hybrid 3B did this on b17. The strict JSON contract also rejected many outputs.
3. **Point to a sentence, then copy it in code.** Preserve full input and avoid a second generation. A deterministic lookup can guarantee where a quote came from. Whether the reader selected sufficient evidence remains an empirical question.

Keep the existing experiment numbers and historical logs intact. This study is the third part of the follow-up.

## Plan fixed before generation

Source revision `f8733e5`. Use only the synthetic fixture. Repeat the same five notes, titles and order for each of the original 72 questions under BM25 and Hybrid. Keep the two searches separate. Use both pinned local Qwen2.5 Instruct readers (1.5B and 3B, 4-bit) with greedy decoding and a 32-token cap. No API calls, repairs, retries or prompt tuning after inspection. No question types, answers, required source counts or evidence labels in the inputs.

Run all four prompts per question, method and model. Keep each group of four in the same batch. Store raw outputs, prompt fingerprints and the exact number-to-sentence map.

| Condition | What changes |
|:--|:--|
| Direct | Replay the original whole-note prompt. Compare byte-for-byte to Experiment 3 and use this fresh run as the paired baseline. |
| Sentence IDs | Put one bracketed number on each sentence, starting at 1 across the five notes. Keep titles and the original examples. Ask for the answer and supporting sentence numbers in one pass. Resolve the numbers locally to exact body text and parent notes. |
| Relabeled IDs | Repeat the sentence prompt with a deterministic permutation of the numbers. Preserve sentence and note order, content, examples and instructions. Check whether selected evidence survives the change. |
| Swapped examples | Keep the direct prompt and replace only cobalt blue with ivory prism and 12 metres with 47 litres. The new phrases are absent from this corpus and have matching token counts. Check whether answers track the example. |

**Primary comparison.** For each reader and search method, compare the answer plus exact note set on the 12 two-source cases, Sentence IDs versus Direct. Keep the original normalized text and bracketed-rank parser. Reject invalid ranks for exact sets. Also require the exact reference sentence set for the stronger sentence-level result. The reference key can be one of several plausible annotations. A copied sentence is verbatim by construction and can still be irrelevant.

**Secondary checks.** Report the 60 answerable, 48 single-note and 12 unanswerable cases separately. Keep missing and invalid citations in the denominator. Measure text, complete and exact note sets, joint passes, coverage of every reference sentence, exact sentence sets, correct uncited UNKNOWN, and paired gains and losses. Use project resampling for the primary contrast. For relabeling, distinguish empty agreement from nonempty evidence stability. For demonstration changes report unsupported example matches on all 72 cases, including changes from one example to its replacement. An overlap alone cannot identify the cause.

This is a development set used repeatedly. Never add denominators across retrievers, models or experiments. Interpret the sentence comparison as the effect of the whole prompt change, including numbering, segmentation and instructions. Preserve negative outcomes. To roll back the local study, revert the new commits on the feature branch. No change to the historical benchmarks is needed.

## Additional probe chosen after inspecting 1.5B

On c24 the direct response matched 12 metres and the swapped response matched 47 litres for both methods on 1.5B. The five notes describe a silver thread on an embroidered map but never specify the length of the route. Changing two examples together leaves several possible explanations.

Before this probe, fix eight combinations for c24. Cross the first example (cobalt blue or ivory prism), number (12 or 47) and unit (metres or litres). Keep the same brackets and numbers, verify equal token lengths, run both models and methods, and retain every result. The original and fully swapped corners also check repeatability. No other question is in this factorial comparison.

Separately remove the entire examples block for all 12 questions without an answer, preserving the instruction to abstain. Compare clean refusals with the fresh direct arm. Selecting this subset uses labels only to define eligibility. No label goes into a prompt. This control cannot measure the effect of removal on answerable questions. Neither probe enters the primary comparison.
