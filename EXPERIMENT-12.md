# Experiment 12 · Do competing rules still disagree after a paraphrase?

[Results](results/meaning/REPORT.md) · [Compare the same example in three forms](results/meaning/review.html) · [Input cases](data/meaning_test.json)

In [s01](results/meaning/review.html#case=s01&variant=conflict&wording=alias), the Glass Heron travels east. One rule gives eastbound trains a six-minute stop. Another gives trains heading east eleven minutes. A reader should flag that conflict and still accept six minutes if the second rule covers [trains heading west](results/meaning/review.html#case=s01&variant=support&wording=alias). The numbers stay fixed.

**The word check passed both tests on 12 of 16 questions with the original terms. Replacing one subject with a synonym left just one pass.** Rewriting the rest of the second sentence left the same one. The survivor was [s10](results/meaning/review.html#case=s10&variant=conflict&wording=rewrite). Both *plastic bottles* and *bottles made of plastic* preserve the two informative words.

### Recognizing a contradiction and accepting a valid exception

To pass one question, identify its conflict and approve its matching non-conflict in both report orders. This is deliberately stricter than counting conflicts. Automatically flagging any two different numbers finds 16 conflicts and raises 16 false alarms on their counterparts.

| Paired pass /16 | Plain | Alias | Alias and rewrite |
|:--|--:|--:|--:|
| Word overlap | 12 | 1 | 1 |
| Direct 1.5B | 0 | 0 | 0 |
| Split 1.5B | 4 | 2 | 3 |
| Direct 3B | 0 | 0 | 0 |
| Split 3B | 0 | 0 | 0 |

**The primary 3B comparison yielded zero paired passes under both methods.** The direct reader printed C nine times across 480 presentations. Every one of those nine was a false alarm. With each rule alone and the number hidden, it answered N on all 128 distinct prompts, exactly half of which should have received Y. The resulting system blocked every answer. It had no unsafe approvals and lost all 32 supported answers at every wording level.

The smaller reader sometimes made the distinction with separate applicability decisions. On [s05](results/meaning/review.html#case=s05&variant=conflict&wording=rewrite), *outdoor concerts* get 64 seats. The second statement allocates 82 seats to *concerts in the open air*. The 1.5B reader judged both rules applicable, so the numerical check flagged a conflict. When [the second rule covered concerts inside](results/meaning/review.html#case=s05&variant=support&wording=rewrite), it correctly excluded that rule. The same method also passed the paired rewrite on [s03](results/meaning/review.html#case=s03&variant=conflict&wording=rewrite) and [s16](results/meaning/review.html#case=s16&variant=conflict&wording=rewrite).

For 1.5B on rewritten text, separate checks reduced unsafe approvals from **48/48 to 5/48**, at a cost of retaining **16/32** correct approvals instead of 32/32. On the second report alone, the reader accepted only five of sixteen applicable rewrites and excluded all sixteen non-applicable ones. A supported answer can still be rejected when the fixed first report is missed. The split method reuses masked predictions in both orders, so its order invariance is mechanical.

### Why the word baseline missed even some plain questions

In [s03](results/meaning/review.html#case=s03&variant=support&wording=plain), the original stop list removes *before* and *after*. Morning and afternoon departures then share the same words. That creates a false conflict. The same filter can also accept two contradictory records. In [s06](results/meaning/review.html#case=s06&variant=conflict&wording=rewrite), *descending elevators* and *lifts going down* express the same direction. The first report repeats the words of the assignment and wins 2 to 1. The second report shares only *trip*. The checker approves 24 seconds despite a competing 32-second rule.

### Did the 3B reader give the same score to every rule?

Its 128 identical N decisions hid differences in how strongly it preferred N. In the [additional check](results/meaning/REPORT.md#additional-3b-diagnostic), the applicable rewrite scored higher than its counterpart on 11/16 questions. This paired ranking uses both alternatives and cannot establish whether either is applicable on its own.

A separate threshold fitted on the original terms of the other 15 questions for each held-out question recovered **5/16 paired passes** after rewriting. It flagged seven real conflicts and two false ones on the near matches. It retained 19/32 supported proposals and incorrectly allowed 6/48 unsafe ones. For example, it distinguished [vans powered by gasoline](results/meaning/review.html#case=s13&variant=conflict&wording=rewrite) from [diesel vehicles](results/meaning/review.html#case=s13&variant=support&wording=rewrite). This exploratory result depends on labeled calibration data. Test a fixed threshold on new cases before relying on it.

### Boundaries

These are short, controlled examples. The study supplies the applicable question, assignment and two records directly. It tests whether the subject is understood across wording changes, with fixed integers and identical units. It does not test retrieval, paraphrased quantities, unit conversions, competing dates or multi-claim documents. The synonym choices vary in difficulty. A result on 16 cases cannot establish a general error rate. Changing the masked question, allowed labels or instructions could affect either reader.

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

## Reproduce

The [main prompt and design](meaning_run.py) were frozen at `5cd4938`. The [independently prepared fixture](data/meaning_test.json) followed in `ec01edd` after its digest was recorded. Subject and unit checks required no corrections. The [additional diagnostic](meaning_margin.py) was specified in `4753dbd` during the initial run, before any masked decisions or their scores were inspected.

From the repository root, use Python 3.11 or 3.14 to replay the saved logs and recalculate decisions, matrices, paired changes, thresholds, report and HTML offline.

```sh
python3 -B meaning_score.py --check
python3 -B -m unittest -q tests.test_meaning tests.test_meaning_view
```

To repeat inference, use Apple silicon with the [pinned MLX environment](EXPERIMENT-3.md#reproduce) and both readers already cached. Reproduction requires no downloads. Generate in a separate folder to avoid overwriting recorded outputs. Inspect any differences in the raw replies or numeric precision across environments.

```sh
set -e
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 3B 1.5B; do
    python meaning_run.py --models models --size "$size" --out "$OUT"
done
python meaning_margin.py --models models --out "$OUT"
python meaning_score.py --folder "$OUT"
python meaning_score.py --folder "$OUT" --check
for file in 3B.json 1.5B.json 3B-margins.json; do
    cmp "$OUT/$file" "results/meaning/$file"
done
```

The runner refuses to overwrite an existing log. Both endpoints use the same 3B chat tokens. The margin pass uses causal right padding, takes the final real token's hidden state, and applies the reader's output projection. Scores are for the individual Y and N tokens. The architecture and conventions are specific to these cached readers.
