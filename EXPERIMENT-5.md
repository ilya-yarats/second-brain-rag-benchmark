# Experiment 5 · Do formatting examples end up in answers?

## Protocol fixed before decoding

Starting point `1a23eff`. Experiment 4 uncovered an example copied on a question about an embroidered map. That question and all previous notes are excluded. Estimate how often **new** questions elicit a displayed answer phrase and how often the output follows a controlled substitution. Test interventions on the same inputs and record their costs. This is a local study, with no changes to the default reader.

### Sample and controls

- 24 fictional projects, each with its own five new notes. Give the reader all five in a deterministic order per project. This isolates behavior after retrieval and keeps the evidence available. No retrieval scores or filters. The note text, order and question are identical across prompts and sizes.
- Each project contributes four single-note questions and four with no answer. Each half has one physical measurement, one other quantity, one colour or material and one named item. The set deliberately stresses questions compatible with demonstration values. It cannot estimate a production incidence rate. Report the two halves separately and never add model denominators.
- Validate before generation that questions are new, each answer is a unique extractive span by note and the example phrases and their distinctive markers are absent from notes and questions. The project ID, expected type, answerability, source and answer key are never inserted into prompts.
- Reuse the two pinned Qwen2.5 Instruct 4-bit readers (1.5B and 3B), greedy decoding, 32 generated tokens. Group each question's eight variants in one batch. No example tuning, repairs or selective reruns. Freeze the protocol, fixture and generation code together before running.

### Variants

A uses the original reader prompt with *cobalt blue* and *12 metres*. B changes those two phrases to *ivory prism* and *47 litres*. The two mixed combinations change one slot at a time. Equal token lengths are checked within the four prompts. The remaining four variants are A and B with an explicit warning about formatting examples, the original prompt with only the UNKNOWN demonstration and the original prompt with the entire example block removed. The instruction to abstain remains in all variants.

Replay two additional policies using only the outputs and visible notes. **Retry** uses the UNKNOWN-only response if A contains a displayed phrase missing from the supplied notes. It estimates the result of a conditional second call using the paired run. **Span check** returns UNKNOWN unless A has at least one valid citation, no invalid IDs and a nonempty normalized answer span in a cited body. The check also converts malformed refusals to UNKNOWN. It assumes extractive answers and cannot establish relevance. Report interventions separately from raw model performance.

### Endpoints and interpretation

1. Primary frequency per size is the fraction of the 192 A outputs whose normalized answer equals either complete displayed phrase after removing citations. Count once per question. Report the same check on B, by answerability and by question type. Count how many exact echoes carry an in-range citation. Check inactive phrases as negative controls.
2. Stronger evidence of dependence is an exact A-to-B switch within the same slot on one question. Also test each slot with the other held fixed at either value. Count a question once across those comparisons. Report whole-phrase containment as a sensitivity check. Partial copying, paraphrases and mere reuse of citation numbers are outside the primary definition.
3. Compare warning A with A on echoes and compare the warned pair on switches. Removing examples eliminates exposure by design. For **every** variant and policy report residual A phrases, answer match, exact source set, joint success, clean UNKNOWN on missing questions, false refusals on known questions and missing-evidence failures beyond literal echoes. An answer with a citation can still be wrong. For success on a known case require a normalized answer match and exactly the reference note. Use the existing benchmark parser and normalization. UNKNOWN requires no citations.
4. Report paired gains and losses against A. Use 5,000 project bootstrap resamples with seed 71, maintaining all question pairs, for A frequency and paired changes in joint success and abstention. These intervals describe variation across these fictional projects. They cannot resolve very rare events or justify extrapolating to users. Check the results from raw traces independently.

A practical fix should reduce observed echoes without trading away correct answers with sources or correct abstentions. Report trade-offs and per-model differences even when no single prompt wins. Rollback is limited to the new study files and the README entry on this local branch.

## Additional diagnostics after seeing early 1.5B output

An early example-free response used `[Note 2]`. Measure a second score accepting that spelling as `[2]` with no other repairs. Keep all primary scores intact. Count changes in normalized answer and source set under A versus B, including changes with no literal match. This describes sensitivity to prompt changes. It cannot identify the cause of each change.

Also evaluate a smaller intervention than requiring every answer to match a cited body. If an answer contains a displayed example phrase absent from all five titles and bodies, replace it with UNKNOWN. Use the actual examples for each prompt. Compare with a conditional retry and the stricter cited-span check. Run the narrow rule against both A and B here. As a separate positive control, replay it on the archived note-level outputs in Experiment 4, including the original map question. Count both successful refusals and withheld answers to answerable questions. Historical controls never enter the new frequency denominator.
