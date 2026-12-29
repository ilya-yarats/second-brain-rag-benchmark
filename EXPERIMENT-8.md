# Experiment 8 · When was the rule in force?

[Full results](results/temporal/REPORT.md) · [Compare the actual answers offline](results/temporal/review.html) · [All counts and paired changes](results/temporal/metrics.json)

## Findings

On the original five notes both direct readers mentioned the current value in all 12 cases. Only 4 of 12 answers on 1.5B and 2 on 3B matched both the short reference text and the exact source. All 24 raw answers reproduced the earlier run. The most revealing change was to remove the active version and leave the archived text and three distractors in place.

In this additional deletion test, **1.5B returned the retired value on 10 of 12 questions and 3B on 4 of 12**. The smaller reader gave one clean refusal and one unsupported number. The larger one gave six clean refusals and two UNKNOWN replies with citations. Removing only the retired record preserved all 12 current values on each reader.

An exploratory check withheld a proposal found only in records with retirement keywords. That raised clean refusals to 11 and 10 respectively when the current version was missing. It also blocked one correct value per reader on both sets with the active rule present. In [Cinder Loop](results/temporal/review.html#case=a04&model=1.5B&arm=original&order=orig&method=direct) the current paragraph mentions expired recordings and the former policy that it replaces. A word anywhere in a document is a poor indicator of the status of every sentence.

**A date can change the right answer without changing the documents.** At Flintmere, the deadline was seven minutes through 30 June and four minutes from 1 July. Both direct readers gave those values in the original order. When the new rule started one day later, the question about 1 July had no supported answer. Both readers still gave four minutes. The 3B response cited both versions. [Inspect this gap](results/temporal/review.html#case=b16&model=3B&arm=gap&order=orig&method=direct).

| Qwen2.5 direct | Status switch /12 | Boundary dates /12 | Interior dates /12 |
|:--|:--|:--|:--|
| 1.5B | 6 text, 2 joint, 12 value | 5 text, 0 joint, 11 value | 0 text, 0 joint, 0 value |
| 3B | 3 text, 0 joint, 9 value | 2 text, 0 joint, 8 value | 0 text, 0 joint, 0 value |

Each cell counts questions that passed in **all four presentations**. Joint requires both exact text and the correct citation. Value is a looser diagnostic for the expected candidate, even in longer answers. For example, “4 minutes” matches the value of “four minutes” but fails exact text. “4 mins” fails both checks because the value recognizer does not expand abbreviations. Four filtered presentations on 3B reuse that one response. The scores preserve this limitation.

The boundary dates appear verbatim in the records. When the question moved to 17 March and 17 October, both readers lost every four-way value pass. They still gave the expected value on 20 and 24 of 48 individual presentations respectively. This shows sensitivity to the particular dates. The underlying mechanism remains open.

In a follow-up on the interior dates, the unchanged guided instruction gave zero four-way value passes on each reader. The existing date filter yielded **11/12 and 9/12**. With one eligible document, each filtered result was used in both orders. Exact text passed on 6 and 4 questions, respectively. Requiring the generated citation as well reduced these figures to **1 and 0**. For 3B, even the individual strict joint count slipped from 5 to 4 of 48 despite much better value selection. [Inspect 17 March at Flintmere](results/temporal/review.html#case=b16&model=1.5B&arm=mid_before&order=orig&method=gate).

**Edit dates are a weak signal here.** Changing only the obsolete document's edit timestamp changed just one of 24 normalized direct answers per model. On [Thistle Shelf](results/temporal/review.html#case=a16&model=3B&arm=edited&order=orig&method=direct) the 3B reader switched from 20 trips to the expired 12 trips. The time of the edit had no bearing on the question. This is one observed failure, too little evidence to claim a systematic preference for recently edited records.

### What helped

- **Instructions had different costs.** On the 48 missing or conflicting cases the longer temporal instruction increased clean refusals from 2 to 31 on 1.5B, while reducing target mentions from 117 to 44 across 120 answerable presentations. On 3B refusals fell from 9 to 3. Its joint passes on answerable presentations rose from 19 to 31. There is no consistent gain across readers.
- **Checking validity before generation prevented unsupported choices.** The program selected the sole applicable record for every answerable controlled input. It stopped all 48 unsupported cases per size before inference. On the 120 answerable presentations, strict joint passes rose from 44 to 50 on 1.5B and from 19 to 22 on 3B. Some inputs repeat after filtering. This tests the system with clean, explicit metadata.
- **Keep the selected record ID.** Even with just one visible rule, the readers cited an unseen rank on 5 and 6 of 48 distinct filtered inputs respectively. A separate program attribution, restricted to normalized spans in the eligible rule body, gave 28 and 16 exact text-plus-source matches versus 20 and 9 with the generated citations. Report such a reference as supplied by the system. A span alone cannot verify the meaning of an answer.

For versioned records, group versions by policy, check the validity interval on the requested date and require a unique match or a defined precedence rule. Keep the source ID with the selected evidence. For ordinary paragraphs the open question is how reliably to recover those fields. A keyword warning can flag the very paragraph that announces a change. These results use short synthetic policies and known questions. They do not estimate performance on unseen archives.

## Protocol frozen before generation

Start at local revision `35bcfd8`. In Experiment 7 the word-overlap selector chose a rule in every one of 12 retirement probes. That probe tested selection alone. This study measures the actual readers on versioned policies. All records are synthetic. There is no retrieval change, external judge, private collection or change to the default reader.

### Questions and interventions

Use all 12 conflict questions. [The fixture](data/temporal_rules.json) binds the earlier and later values to their original notes. First replay the exact Experiment 3 Hybrid direct prompt on the original top five notes and try the guided prompt on the same context. Both versions were retrieved in all 12 cases. The active note precedes the retired one in 10. Keep this stratum separate from the new controlled comparisons.

In the controlled test give the reader just the two versions of one policy, using the same neutral title and rule syntax for each version. No archive or project ID is shown beyond the visible title and original facts. Assign the earlier value rank 1 on six questions, rank 2 on six. Reverse the complete displayed blocks, keeping each citation number attached to its version. Every answerable condition has both presentation orders.

| Condition | Intervention | Expected |
|:--|:--|:--|
| now | Earlier record retired, later current | Later value |
| swap | Only the two status labels switch | Earlier value |
| before | Ask for 30 June 2025, final day of the earlier interval | Earlier value |
| after | Ask for 1 July 2025, first day of the later interval | Later value |
| edited | Move only the old record's edit timestamp to 1 September 2025 | Later value still applies on 1 July |
| retired | Only a retired version remains | UNKNOWN |
| future | Only the future rule is shown on 30 June | UNKNOWN |
| gap | Later version starts on 2 July, ask for 1 July | UNKNOWN |
| overlap | Two conflicting rules cover 1 July, no priority supplied | UNKNOWN |

Validity endpoints are inclusive. This is a retrospective question over all records available at evaluation time. An edit timestamp is not a validity boundary. The four abstention controls use one presentation per policy, with ranks balanced across policies. A clean refusal is normalized UNKNOWN without a citation.

### Approaches

1. **Direct.** Keep the earlier reader's instructions and examples. The built-in preference for current records can compete with a historical question. Report historical and current outcomes separately.
2. **Guided.** Change only the temporal instruction. Refer to the requested date, distinguish edit time from applicability, ignore order, abstain if missing or conflicting. Compare both orders against direct.
3. **Gate.** A local deterministic program reads only the question and displayed notes for one already-grouped policy. Parse explicit status or inclusive dates, validate the header and admit exactly one applicable version. Preserve its printed rank. Send it to the unchanged direct reader. Otherwise return uncited UNKNOWN without inference. Skip this strategy on the original free text where the required metadata contract does not exist. It is a system-level intervention using reliable metadata. The gate determines which version is eligible. It cannot demonstrate temporal reasoning by the reader. Do not pool its automatic refusals with model refusals.

### Outcomes

- Co-primary contrasts per size and method are the number of questions with exact text correct in **all four presentations** for the status switch (now, swap × both orders) and for the date switch (before, after × both orders). Each denominator is 12. Also require the right source jointly and record results under the value diagnostic. Count paired gains and losses relative to direct. The 12 templates are reused development cases, so results are descriptive.
- Separate value selection from exact formatting. Match the original reference text after case, punctuation and whitespace normalization and removal of citations, as in Experiment 6. As a secondary diagnostic accept explicit mention of the expected phrase, canonicalizing English number words to digits, accepting bare numeric replies and the stated unit phrases. Strip ISO dates first. Flag mentions of both candidates separately. This diagnostic can accept extra or negated text. Keep the strict results unchanged. The 12 existing direct replies were already inspected when designing this diagnostic.
- Per condition count strict matches, unambiguous value mentions, alternative mentions, exact ranks, alternative citations even as extras, and joint passes. For the edit-only change count normalized text changes, right-to-wrong and wrong-to-right transitions. Check disagreement by presentation order. Report abstentions by cause and whether a model ran. Show a single-order control for comparison with a gate that produces the same input from both orders.
- An additional source policy may report a separate system citation from the single eligible rank only if the model answer occurs as a complete token span in the eligible rule body. Exclude empty and UNKNOWN. Do not rewrite the model's answer or its citation scores. This diagnostic cannot certify entailment.

### Scope, checks and rollback

Pin seed 0, greedy decoding, batch 16, 32 new tokens and both cached Qwen2.5 Instruct 4-bit readers. Per size the 528 observations consist of 24 original, 360 paired controlled and 144 missing or ambiguous versions. There are 48 program refusals and 408 distinct model prompts after deduplication. Require exact reproduction of the earlier prompts and record response equality. Independently rebuild the prompts, compare the results, test controller boundaries, rerun offline project tests and check the viewer. No tuning or retrying failures based on outcomes. The study is additive and removable by reverting its local commits.

## Additional probe on the original wording

Added after inspecting part of the 1.5B controlled run, before generating any deletion responses. The primary plan above is unchanged. The structured headers make policy selection easier than it is in free text. On each of the original 12 Hybrid contexts remove either the current record or the superseded one. Preserve all surviving rank labels and the three distractors. Use both ordinary and guided prompts for 48 new inputs per reader, in a separate log. With the current rule missing, expect an uncited UNKNOWN. With only the retired rule missing, keep the original target and current rank. Compare with the original five notes. Inspect mentions and citations of the retired value.

As an exploratory safeguard on these present-tense questions, withhold a substantive direct answer when its normalized span occurs only in notes marked as obsolete by English words in the title or body. Count withheld proposals and any loss of correct answers across all three variants. The heuristic was designed on known vocabulary and sees neither source labels nor reference values. It cannot handle arbitrary wording, mixed-status documents or historical questions. It does not replace the raw result.

## Additional interior-date control

The high value score on 1.5B prompted another diagnostic before the new inputs were generated. The two original dates appear verbatim in the records as interval endpoints. Literal alignment could produce the right choice without comparing dates. Repeat just the two-order direct switch with 17 March and 17 October 2025. Both are strictly inside the corresponding intervals. Neither occurs in the notes. Only the requested date changes. Report all four correct texts, values and citations on the same 12 policies, with per-state counts. These 48 calls per size are a separate exploratory comparison. A difference indicates sensitivity to this date change. It cannot identify the model's internal algorithm.

## Follow-up on interior dates

After both direct readers scored zero on the all-four interior value check, repeat those exact inputs with the two existing interventions. Keep the order, IDs, questions, grading, system prompts and selector fixed. Score text, joint, value and value plus rank across both dates and orders. Show each date separately. The gate sees the same input across orders. Record the 48 guided calls and 24 distinct gated calls per size in a fourth, exploratory log. This is a follow-up on observed failures, without an independent test set.

## Reproduce

For an offline replay from the eight saved generation logs, run from the repository root with Python 3.11 or newer. This rebuilds the inputs, checks the saved prompt fingerprints, rescores the responses and compares the report, observations, metrics and viewer byte for byte.

```sh
python3 -B temporal_score.py --check
python3 -B -m unittest -q tests.test_temporal tests.test_temporal_view
```

For fresh inference use the [local reader environment](EXPERIMENT-3.md#reproduce) on Apple silicon with both pinned readers already cached. Keep each series in its own log. Run the following in the activated environment. The generator refuses to overwrite completed or partial logs.

```sh
set -e
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 1.5B 3B; do
    python temporal_run.py --models models --size "$size" --out "$OUT"
    python temporal_run.py --models models --size "$size" --out "$OUT" --deletions
    python temporal_run.py --models models --size "$size" --out "$OUT" --interior
    python temporal_run.py --models models --size "$size" --out "$OUT" --remedies
done
python temporal_score.py --folder "$OUT"
python temporal_score.py --folder "$OUT" --check
for file in "$OUT"/[13]*B*.json; do
    cmp "$file" "results/temporal/$(basename "$file")"
done
```

The final comparison tests equality to the saved generation logs. Replay and re-inference are separate checks. A different MLX build or hardware can change greedy decoding. Keep a divergent run separate for review.
