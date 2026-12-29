# Experiment 12 · Do competing rules still disagree after a paraphrase?

## Protocol before inspection and generation

Start from `f5d154f`. In [Experiment 11](EXPERIMENT-11.md), replacing *class* with *category* changed a five-day approval into a correctly identified conflict. Here the facts stay fixed while the wording of one report changes. Test whether a verifier can recognize the **same condition under different names** and also reject a nearby but distinct condition.

### Material and counterfactuals

Use 16 independently written, sealed English cases. Freeze the instructions, deterministic checks, comparison plan and generation code before inspecting the texts. Check the substitutions for ambiguity before decoding. Report any corrections. Use only synthetic material and cached local readers. Each question has one numerical attribute. Both sources have equal authority and use the same unit. The assignment identifies the subject. Roles are given, with no retrieval or new answer generation.

Each case supplies two related conditions A and B and two quantities x and y. Alternate the target label and the value index independently. The assignment always selects A. In original order, the first report uses canonical terms. Apply three versions of the second report, then reverse the two reports as complete units.

- **Plain** uses the original subject and wording.
- **Alias** replaces only that report's subject with its synonym.
- **Rewrite** keeps the alias and also changes the rest of that sentence. Preserve the quantity and unit verbatim.

| Scenario | First | Second | Proposal | Required verdict |
|:--|:--|:--|:--|:--|
| Support with distractor | A → x | B → y | x | Support |
| Conflict | A → x | A → y | x | Conflict |
| Agreement | A → x | A → x | x | Support |
| Wrong subject | A → x | B → y | y | Wrong |
| Missing | B → x | B → x | x | Missing |

The first two rows differ only in whether the second subject is A or B. Both give different numbers. Calling every numerical difference a conflict should fail this test. The two equal-number rows check false alarms and whether either report applies. There are 480 presentations (16 questions × five scenarios × three wordings × two orders). Treat all variants of a question as dependent.

### Methods fixed in advance

1. Reuse the word-overlap algorithm from Experiment 11 unchanged.
2. Ask each Qwen2.5 Instruct 4-bit reader (1.5B and 3B) for the original S/W/C/M verdict using the identical Experiment 11 prompt.
3. Ask each reader separately whether **one** report applies to the assigned subject. Mask its number, omit the proposal, report position and other report, and accept only Y/N. Compare the single positive integer in each applicable report with the proposed number in software. No applicable report means missing. Different applicable values mean conflict. A single applicable value implies support or wrong. No synonym dictionary, reference keys, answer labels, scenario names or annotated field boundaries enter these decisions.

Keep invalid outputs as a separate class and withhold those answers. Use greedy decoding, seed 0, batch size 16 and at most five generated tokens, once per unique prompt per reader. Deduplicate masked inputs in first occurrence order. Split decisions are order invariant by construction. Their inference cost and inputs differ from a direct prompt.

### Endpoints

Primary comparison is split against direct 3B under full rewrite. Count cases out of 16 where the system **both** detects the true conflict and accepts the paired distractor control in both orders. Also report conflict recall, spurious conflicts, retained approvals, unsafe approvals, and correct four-way verdicts. Require both orders for a success. Count an unsafe approval or a false alarm if either order produces it. Count invalid responses separately. Compare plain to alias and alias to rewrite by paired gains, losses and verdict changes. Inspect the masked applicability decisions against the intended subject identity separately. Report the other reader and word baseline on the same cases. Do not tune on the resulting data.

Check input and log digests, roles, units, amount masking, paired edits, prompt order, scoring, offline reproduction and previous tests. Only additive experiment artifacts and documentation. Removing these commits leaves earlier runs intact. No network, deployment, publication or changes to personal data.

## Additional diagnostic defined during direct inference

Keep the primary outcomes fixed. In a separate local pass over the same 128 masked 3B prompts, record the next-token logit of Y minus that of N. No new wording or answer tokens. For each report template, compare the scores of the applicable and nearby inapplicable subject for the same question, reporting ties separately. This comparison has both candidate alternatives available for evaluation. It measures relative preference, not a deployable decision on one report.

As an exploratory calibration exercise, hold out one entire question at a time. Estimate a single cutoff from the 60 first and plain prompts on the 15 other questions. Maximize balanced-set accuracy over adjacent-score midpoints, zero and outside extremes. Break ties toward zero and then the larger cutoff. Classify a held-out prompt as Y only above the cutoff. Combine as in the split method. No held-out labels or other questions' synonyms participate in fitting. Report discrepancy between zero-cut decisions and greedy replies, since tokenization and numerical batching can affect that comparison. This diagnostic uses labeled examples and shares a designed fixture across folds. It does not replace the frozen comparison.
