# Experiment 5 · Do formatting examples end up in answers?

[All tables](results/examples/REPORT.md) · [Compare any response offline](results/examples/review.html) · [New questions and notes](data/example_holdout.json) · [Counts and IDs](results/examples/metrics.json)

**The answer followed a formatting example on fresh questions, even when the correct fact was visible.** On P18q3 the first note says the tyre pump has a *bright yellow* handle. The 3B reader gave `cobalt blue [2] [1]`. Replacing the examples changed the answer to `ivory prism [1]`. Both responses cite the note containing the correct colour.

| Qwen2.5 | A exact /192 | A, answer present /96 | A, answer missing /96 | B exact /192 | A → B exact switch /192 |
|:--|--:|--:|--:|--:|--:|
| 1.5B | 2 (1.0%) | 0 | 2 | 5 | 2 |
| 3B | 6 (3.1%) | 2 | 4 | 5 | 4 |

All A and B matches carried at least one in-range citation. The exact answer followed the replacement in the same slot on 2 and 4 questions respectively. Changing one slot at a time reproduced those switches. The A frequency has a 95% project bootstrap interval of 0.0–2.6% on 1.5B and 1.0–5.2% on 3B. The examples are deliberately absent from this synthetic fixture. Different examples, model families or question mixes can give other rates.

**Wider sensitivity.** A → B changed the normalized answer on 22 questions for 1.5B and 19 for 3B. Of those, 17 and 12 contained neither active phrase in their respective outputs. Citation sets changed on 35 and 38 questions. A filter for literal phrases misses these changes.

### What helped

Joint success requires the right answer with exactly the right source. The first and third numeric columns below count successes on 96 answerable questions. The other columns count correct refusals on the 96 missing cases.

| Intervention | 1.5B joint | 1.5B refusals | 3B joint | 3B refusals |
|:--|--:|--:|--:|--:|
| Original A | 65 | 61 | 42 | 65 |
| Add a warning | 62 | 65 | 36 | 76 |
| Keep only UNKNOWN as an example | 8 | 75 | 30 | 70 |
| Drop all examples | 24 | 73 | 25 | 47 |
| Retry A selectively in replay | 65 | 63 | 42 | 67 |
| Require a span in a cited note | 65 | 84 | 42 | 94 |
| Block an unsupported example phrase in A, exploratory | 65 | 63 | 42 | 69 |

- **Keep the formatting examples for this reader and screen their values.** The narrow rule in [example_score.guard](example_score.py) checks whether the answer contains a complete displayed example missing from every visible note. If so, it emits uncited UNKNOWN. It needs only the raw answer, visible notes, ordered context IDs and the displayed phrases, with no model call or answer key. The default benchmark reader stays unchanged.
- This removed all exact A and B matches by construction. In A it corrected 2 and 4 missing-case failures. On 3B it also withheld two incorrect responses to answerable questions. It recovered neither fact. The rule leaves 33 and 27 missing-case failures in A. Overlapping real values and partial copies need separate tests. An isolated number can still pass through, as with `47 metres [1]` under AB on P18q5 with 1.5B.
- A warning left 2 A matches on 1.5B and 4 on 3B. On 3B with B the count rose from 5 to 10. Dropping every example hurt joint success. Accepting the extra format `[Note N]` raised the 1.5B no-example score from 24 to 29, still far below 65.
- The strict cited-span policy removed 8 and 30 correct texts with inadequate citations. False refusals rose from 5 to 28 and from 1 to 49. Unchanged joint scores are expected given unique extractive keys. A clean refusal can conceal a lost correct answer if text accuracy is ignored.
- Historical check only. On Experiment 4's c24 the narrow rule blocked both *12 metres* and *47 litres* under both retrieval methods and sizes. This does not add any new questions to the sample.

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

After completing 1.5B, inspect single marker matches separately. One mixed prompt elicited *47 metres* in response to *47 litres*. Report answers containing a distinctive token of a displayed example but no complete displayed phrase. Use only the six reserved tokens in the fixture check. A lone number or colour word is weak evidence and stays outside the primary count.

## Reproduce

The fixture, prompts and protocol were frozen in commit `4c74dc4`. Eight generations per question give 1,536 responses per model, 3,072 total. Every policy and extra diagnostic reuses those outputs or the separately identified Experiment 4 controls. No extra sampling is hidden in the scores.

From the repository root, verify the recorded runs with Python 3.11+ and the standard library.

```bash
python3 -m unittest -q tests.test_examples
python3 example_score.py --check
```

For fresh decoding use [the pinned environment](README.md#run-retrieval-and-generation-from-scratch) with both [local readers](EXPERIMENT-3.md#reproduce). With the assets already present, the following commands run offline and write to a new folder.

```bash
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 1.5B 3B; do
  python example_run.py --models models --size "$size" --out "$OUT"
done
python example_score.py --folder "$OUT"
python example_score.py --folder "$OUT" --check
```

The scorer verifies the dataset, context, model identifiers, settings, prompt hashes, arm order and row completeness. Tests also pin the released trace bytes. Hardware and runtime changes can affect fresh decoding. The report links use the repository layout. The HTML comparison works as a standalone file.
