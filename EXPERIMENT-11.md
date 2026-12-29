# Experiment 11 · Do the cited sources actually agree?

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
