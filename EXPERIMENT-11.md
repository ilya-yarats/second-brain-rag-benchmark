# Experiment 11 · Do the cited sources actually agree?

[Full results](results/verify/REPORT.md) · [Inspect the decisions offline](results/verify/review.html) · [20 synthetic cases](data/verify_test.json)

**The difference between a wrong rule and a conflict matters.** A 45-minute limit for Clover can coexist with a 90-minute limit for Thistle. In [b23](results/verify/review.html#case=b23&variant=base&expected=wrong), the question concerns Thistle. The answer 45 minutes borrows the rule for Clover. In [h09](results/verify/review.html#case=h09&variant=conflict), two equally authoritative reports about the **same AV 28** class specify five days and eight days. Neither value is safe to confirm.

On the 88 pairs carried forward from Experiment 10, a program comparing words from the assignment with each rule blocked 40/40 false approvals and retained 48/48 supported answers. That replay has no true conflicts. The two rules in each lookup use parallel wording. This makes it easy for one distinctive word to identify the right rule.

### What changed on the new cases

On 20 independently written questions with five conditions each, the word check kept **39 of 40** supported answers in both orders. It blocked **51 of 60** unsupported or disputed proposals in both orders. Nine went through. Three were conflicts and six lacked an applicable record. All 20 proposals that borrowed a value from the wrong subject were blocked. Only 19 received the precise wrong-subject verdict.

In the conflict condition it explicitly diagnosed **15 of 20** disputes. It rejected two more for the wrong reason, accepted three, and raised four false alarms among 80 other cases. When a condition was missing, it explicitly recognized the absence in only 8 of 20 cases.

| New cases | True approvals kept /40 | Unsafe approvals blocked /60 | Conflicts explicitly recognized /20 | Conflict false alarms /80 |
|:--|--:|--:|--:|--:|
| Answer span | 40 | 0 | 0 | 0 |
| Word overlap | 39 | 51 | 15 | 4 |
| Qwen2.5 1.5B | 39 | 0 | 0 | 3 |
| Qwen2.5 3B | 19 | 57 | 0 | 9 |

**The 3B reader and the word check both withheld 17 of 20 conflicts.** They rejected different cases and gave different reasons. On the 40 conflict presentations, 3B said wrong value 36 times, support three times and conflict once. It never identified a conflict in both orders. In [h11](results/verify/review.html#case=h11&variant=conflict), switching the order changed its decision from reject to approve. Across all 100 pairs it changed labels 12 times and changed release decisions five times.

The 19 correct approvals by 3B all came from the 20 agreement cases. It retained **0/20** in both orders when only one report applied. On the old replay, 3B blocked all 40 wrong proposals but also blocked 43 of 48 correct ones. The smaller model tended to approve. On new material it approved 195 of 200 presentations, allowing each unsafe proposal in at least one order. Both models returned parseable labels on every presentation. Conclusions concern these exact prompts, quantized readers, and short constructed passages.

### How a single word changes the decision

Both AV 28 records repeat the device code. The five-day record also repeats the word *class* from the assignment. Three matching words beat two, so the verifier approved five days despite the conflicting eight-day rule. In a separate diagnostic, changing *class* to *category* in the five-day record changed the verdict to conflict under both orders. The numbers and device stayed fixed. The [automated test](tests/test_verify.py) captures this sensitivity.

In [h18](results/verify/review.html#case=h18&variant=missing), the handles are in a blue bin numbered 302. Neither report covers it. The verifier picked the shelf for a **green** bin numbered 302. A strong partial match can conceal missing evidence.

### What a stricter filter costs

After inspecting errors we tested a stricter rule on the same data. Approve only when the original word check accepts and either both reports contain the answer or one report has at least two more matching words. No false approval survived. Only **25 of 40** supported answers remained. Twenty of those came from duplicate agreement, leaving just **5/20** when only one record applied. On the earlier replay, only **4/48** true answers survived. This is a poor trade for general use.

Requiring agreement from 3B and the original word check also blocked all 60 unsafe proposals. It kept 19 of 40 supported answers, all from agreement cases. Requiring 1.5B approval instead retained 38 while still allowing nine unsafe answers. Neither combination consistently confirmed correct answers when only one report applied.

A useful next check would extract the complete condition from each passage and compare each qualifier independently, especially codes, directions and colors. Evaluate on fresh wording and aliases. The current study supplies evidence roles, short passages and a single-valued question. It does not test arbitrary conflicting prose, the effect of dates or end-to-end retrieval. No system was deployed.

## Protocol frozen before inspecting test wording or running the checks

Start at `bdc659e`. [Experiment 10](EXPERIMENT-10.md) recovered both source IDs for 40 of 48 deliberately false proposals. In the Thistle example both reports could be true. The error was applying a value from a different environment. A genuine conflict requires two incompatible values for the **same** condition. The verifier must also handle agreement and a missing condition.

### Inputs and labels

Every test presents a question, a fixed proposed answer, a statement assigning the relevant condition, and two equally authoritative reports about a single-valued attribute. The reports can be two rules in the same document or two separate records. Evidence roles are supplied. No document retrieval, answer generation, rewriting, dates, private notes or external inference. The verifier never receives the key list, alternative value list, expected label, IDs, case type or a count of applicable records.

- **S** means at least one report applies and every applicable report supports the answer.
- **W** means the applicable reports agree on a different value. A quote about some other condition can contain the proposed answer.
- **C** means two applicable reports disagree with each other.
- **M** means neither report applies.

Only S releases an answer. All other outputs withhold it. Preserve malformed outputs separately. Withholding does not count as identifying a conflict. No preference between sources is assumed.

### Paired comparisons

1. Reopen the [saved proposals](results/posthoc/alternatives.json) from Experiment 10. Gate only entries with two selected sources. All 48 supported proposals and 40 false approvals qualify. The other eight wrong proposals lacked the second selection already. Reuse the selected linking sentence and show both rows of the selected lookup in their original order. This adds the competing row to the evidence. This is a development replay, with 12 questions and four interventions per question.
2. Independently author 20 synthetic English cases and seal the wording before developing the verification code. SHA-256 `0b28e1e6199e477ff970ba366c06b2d33c5da865338d707043beb16a2f503b4d`. Each has one question, an assignment, two report templates, three conditions and two possible values. Wording stays hidden until the prompt and deterministic rules are fixed. The construction scheme is known. Check data quality separately, document defects and do not tune on the results.
3. For each new question assign A, present A→x and B→y. Propose x (support), then y (wrong). Replace B with A while retaining y for a true conflict. Assign C while retaining A→x and B→y for missing evidence. Use A→x in both reports for agreement. Balance the proposed value for missing and conflict, rotate condition names, vary the matching template. Repeat with the two complete reports reversed. This gives 100 paired decisions from 20 questions. Repetitions are dependent. All proposed answers appear verbatim somewhere by design.

### Four checks

- Accept if the normalized proposed answer appears in either report. This permissive control represents accepting a span without checking the condition.
- Compare word sets. Compute content words from the assignment excluding the question and proposed answer, using the existing stop list. Prefer the report with more distinct matching words. If the overlap sets are identical, require two shared terms or a token containing a digit, then flag a conflict when exactly one report contains the answer. Both hits mean support. Treat weak or unresolved ties and absent overlap as missing. This narrow heuristic assumes a single value, a literal proposal and two competing reports.
- Ask each cached Qwen2.5 Instruct reader (1.5B and 3B, 4-bit) for S, W, C or M. Exact uppercase letter after trimming, greedy, five new tokens, batch 16, seed 0. Use the same displayed data for both. One generation per distinct prompt per reader. No repair or retry.

### Outcomes and checks

For replay measure preserved true approvals out of 48 and blocked false approvals out of 40. For the new cases count true approvals retained in both orders out of 40, false approvals in either order out of 60 and explicit conflict identification in both orders out of 20. Break these down by variant. Count label changes under reversal, invalid replies, missed true answers and false conflict alarms. Also report per-presentation confusion matrices. A system that blocks everything fails the preservation test. Compare error types without pooling datasets or treating repeated questions as independent.

Pin the old selections and new fixture. Rebuild prompts, scores and viewer offline, verify order symmetry, check archived examples independently, and run regression tests. Additive local artifacts only. Reverting these commits leaves prior experiments intact.

## Reproduce

The [verifier, prompt and protocol](verify_run.py) are frozen at `8d30eac`. The [previously sealed cases](data/verify_test.json) were added in `a0ccdeb` after the freeze. Run the following from the repository root to rebuild every prompt, decode the recorded replies, recalculate paired metrics and compare the generated viewer byte for byte. The replay uses only the standard library.

```sh
python3 -B verify_score.py --check
python3 -B -m unittest -q tests.test_verify tests.test_verify_view
```

For a fresh run on Apple silicon with both readers already cached, activate the [pinned MLX environment](EXPERIMENT-3.md#reproduce). The generator verifies local files, never downloads weights and refuses to overwrite a run. Use a separate directory to compare any numerical variation.

```sh
set -e
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 1.5B 3B; do
    python verify_run.py --models models --size "$size" --out "$OUT"
done
python verify_score.py --folder "$OUT"
python verify_score.py --folder "$OUT" --check
for size in 1.5B 3B; do
    cmp "$OUT/$size.json" "results/verify/$size.json"
done
```
