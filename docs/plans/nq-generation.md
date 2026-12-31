# Series 2 · Experiment 3 · Why does the reader abstain?

**Design only.** No new data selection, inference, weight downloads or device
transfers. This proposal builds on [experiment 2](../../results/nq_200/REPORT.md)
at `cdebc00734cc41b75633e9eb4112ffc27017d4a7`. Start execution only after review.

## What would count as progress?

The previous reader returned UNKNOWN 165 times, failed the citation format
31 times and delivered four answers. In 104 of the 160 reference questions
the top five included an accepted paragraph. The reader declined 83 of those
104, including 82 where that paragraph contained the normalized answer.
A literal mention alone cannot establish support. Seven of 14 single leading
citations were supported in the [separate format audit](../../results/nq_200/format/review.json).

The objective is **more correct answers with evidence**, subject to a limit on
unsupported answers. Count every question, including refusals. Never select a
winner by valid JSON, response rate or precision on delivered answers alone.
Leave the second-reader filter off. Both model sizes will generate answers.

## 1. Diagnose the previous failures

Use the archived [questions](../../results/nq_200/queries.json), [rankings](../../results/nq_200/ranking.json),
[passages](../../results/nq_200/passages.json) and [raw strings](../../results/nq_200/generation.json).
These cases have already influenced the design. They are diagnostic only.

1. Replay the original parser and a prespecified prefix-tolerant parser on
   the same 200 strings. Tolerate exactly one initial or final citation, reject
   mixed UNKNOWN, multiple IDs, multiline output and out-of-range IDs. Keep
   restored citations separate from new generations.
2. Take **all 104** reference hits, including the 21 where the original model
   attempted an answer. Two blind reviewers check whether each reference
   answer follows from the highest-ranked accepted paragraph at the snapshot.
   Hide the earlier decision. Report the 83 previous refusals as a subgroup.
3. With the 1.5B reader, use the old text format and a common count-neutral
   instruction for the following five paired conditions. Keep the original
   48-token limit. Re-run the five-passage control with that wording so the
   intervention never silently changes the prompt. Log identical inputs once.

| Condition | Change | What the comparison can show |
|---|---|---|
| Original five | Same order and IDs | Reference for these interventions |
| One accepted paragraph | Keep the original citation number | Improvement suggests sensitivity to competing context or length |
| Accepted paragraph first | Move only that paragraph, keep IDs attached | Compare with last to test position at constant source identity |
| Accepted paragraph last | Same four other passages in the same relative order | Check whether the answer follows position or stays with the source |
| Answer only | Original five, remove the citation requirement | Test whether requiring a citation suppresses an otherwise correct answer |

The single-paragraph condition uses privileged information. Never include
it in end-to-end scores. The answer-only condition has no citation and can
only inform extraction. Use comparisons on matched questions. A rescue is
a previous refusal followed by a correct answer, with support when cited.
A rise in wrong guesses is a cost. Track the reverse transitions as well.
Label the association with an intervention, without inferring the model's
internal reason. The [position study by Liu et al.](https://arxiv.org/abs/2307.03172)
motivates the order control.

## 2. Freeze a fresh evaluation split

* Use [the same public NQ revision](https://huggingface.co/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc)
  and [data terms](../../results/nq_200/README.md#attribution). Start with
  validation shards 03 and 04. Add 05 then 06 only for unmet eligibility.
  Verify published checksums first. No personal notes or private corpora.
* Reuse the [eligibility rules](nq-200.md#2-freeze-200-real-questions-before-generation)
  with seed `nq-generation-v1`. Target 120 higher-agreement, 40 lower-agreement
  and 40 null cases. A null label describes one original page. Evidence elsewhere
  still counts. Do not condition selection on retrieval success or model output.
* Exclude all pilot and experiment 2 questions, IDs, titles and revisions,
  including the old search collection's pages. Remove duplicate passages
  and check normalized questions against both earlier samples at word-set
  Jaccard ≥ 0.85. Keep one question per page. Record exclusions and verify
  that accepted locations remain indexable after deduplication. If short of
  a quota, report the deficit before modifying the protocol.
* Run the same BM25 over one new shared collection. Freeze the top five
  and display IDs once. Save content, snapshot URL, candidate index, token
  offsets and hashes. Never add a missing reference or rank by the answer.
  Test that removing the hidden key leaves inference messages unchanged.
* Lock code, prompts, schema, parsing rules, model files and evaluation
  criteria before seeing new model outputs. No prompt selection on this split.
  Keep the old 200 and new 200 results separate.

## 3. Cross model size, output format and abstention wording

Use the existing [pinned Qwen2.5 Instruct 4-bit readers](../../models.py).
Give the 3B generator the same 48-token allowance as 1.5B. The previous
five-token limit applied to verification only.
Every question receives the same evidence in the same order across all cells.
Change one factor at a time within paired comparisons.

| Factor | Levels |
|---|---|
| Generator | 1.5B and 3B |
| Requested format | Short answer with one trailing citation, or one JSON object |
| Evidence instruction | Original abstention wording, or explicit support test |

**Eight primary conditions × 200 questions = 1,600 generations.** For both
sizes, reproduce the [original generation instructions](../../nq_200/run.py)
for the text baseline. Split the prompt into locked common text, evidence
policy and output syntax. In JSON conditions remove the text-specific citation and UNKNOWN instructions.
In the second policy replace only the evidence
rule with “If one passage directly answers the question, copy the shortest
supported answer. If no passage does, abstain.” Express the abstention
syntax in the format-specific instruction. Preserve the same scope and units.
Use no filled examples. Keep temperature 0, seed 0, the same MLX environment,
a 4,096 input-token cap and a 48 output-token cap across all primary cells.
Record stop reason and tokenize the raw response. Flag truncation separately.

| Output | Valid answer | Valid refusal |
|---|---|---|
| Text | Nonempty single-line answer followed by one ID in brackets, 1–5 | Exactly UNKNOWN |
| JSON | Exactly two keys, `answer` as a nonempty string and `source` as an integer 1–5 | Both values null |

Reject duplicate JSON keys, booleans as IDs, extra prose, empty strings,
partial nulls, mixed decisions, missing or invented citations. Never silently
repair, retry, or select the better of two outputs. Report prefix-tolerant
text scores separately. Report a correct extractable span with broken syntax
as a format loss only after an independent reading.

**Separate constrained-decoding control.** For both Qwen sizes repeat the
JSON request under the original evidence rule, with schema enforcement during
decoding. Budget 400 calls. Keep the identical prompt and both refusal and
answer branches available. Check token masks, Unicode, escaping, EOS and
nulls on development cases first. A valid JSON request alone does not
enforce a schema. If the pinned runtime cannot enforce it reliably, mark
this arm unavailable and retain the eight primary cells. The distinction
follows the [JSONSchemaBench evaluation](https://arxiv.org/abs/2501.10868).

## 4. Other models worth comparing

Use two prespecified cells for each extra model, text and requested JSON
under the original evidence rule. Score each on all 200 fresh questions.
Keep cross-family results exploratory and use each model's native chat
template. A model template, tokenizer and training can all affect behavior.

| Priority | Candidate | Purpose | Published weight file |
|---|---|---|---:|
| First extension | [SmolLM3 3B 4-bit](https://huggingface.co/mlx-community/SmolLM3-3B-4bit/tree/d3a7e0594d6642dbcfb7d149bed8b0bdf49f95ce) | Compare a different family near 3B with Qwen 3B | 1.73 GB |
| Optional ceiling | [Qwen2.5 7B Instruct 4-bit](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit/tree/c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed) | Check whether gains continue beyond 3B within the family | 4.28 GB |

Peak memory must be measured separately from these weight file sizes. For SmolLM3 verify
[non-thinking mode](https://huggingface.co/HuggingFaceTB/SmolLM3-3B) on development
inputs and record the rendered template. Do not compare a response budget
spent on reasoning traces with a short extraction budget. Check availability,
license, tokenizer and local memory before downloading an optional model.
Decide feasibility before seeing evaluation scores. Each extra model costs
400 generations. Exclude an incompatible model and state why.

## 5. Guard against rewarding guesses

For each evaluated configuration run 20 no-evidence controls selected in
seed order from the reference questions, plus 20 removal controls from the
first eligible reference hits. Remove every accepted location from the five,
preserve remaining passage IDs and use a count-neutral instruction with a
matched intact control for the removal test. Record actual counts when fewer
cases qualify. A second valid source may remain. Review it directly. Keep
all interventions out of the 200-case score.

Shuffle unique question, answer, title and cited paragraph tuples. Obtain two
independent blind readings with short reasons, hiding model, format, rank,
reference and the other reading. Count clear support, insufficient evidence
and unresolved scope separately. Use unresolved on disagreement and report
sensitivity to each ledger. Never use either generator to certify its own
answers. Record aliases and equivalent dates separately from exact match.

| Outcome | Denominator |
|---|---|
| Primary benefit, normalized exact answer with clear support | 160 reference cases, including search misses and refusals |
| Primary harm, unsupported answers delivered | All 200 |
| Refusal despite available evidence | Reference hits with independently confirmed support, plus all reference hits for comparison |
| Retrieval recall at one and five, exact match, token F1, accepted citation, joint success | 160 references |
| Malformed, truncated, explicit refusal, delivered, unclear | All 200 and each group |
| Precision among delivered, alternative supported locations, S/N/U | Delivered cases with explicit counts |
| Latency, generated tokens, peak memory, throughput | Per model, device and cell, timed outside loading |

Compare the three primary effects by averaging within question over the other
two factors. Report JSON minus text, explicit policy minus original, and 3B
minus 1.5B. Show each cell and paired gains and losses as well. Resample
whole questions within strata 10,000 times with seed 0, preserving all arms.
Use 95% intervals for descriptive results and 98.33% intervals for the three
primary benefit contrasts. Report small or degenerate intervals explicitly.

**Proposed decision rule.** Advance a change to another evaluation only if
its adjusted lower bound for benefit exceeds zero and its observed increase
in unsupported deliveries is at most two per 200 on the same paired scale.
Flag every answer without evidence. Any such output blocks recommending
automatic release for that configuration. The two-case tolerance is a
proposed research threshold, with zero-tolerance sensitivity. A fall in UNKNOWN
alone cannot qualify. If results are mixed, show the trade-off without choosing
a winner.

## 6. Which Mac should run it?

The current MacBook Pro 13 has an Apple M1, 16 GiB memory and eight GPU cores.
The previous 200 generations took 237.44 seconds of model time on this setup.
For scale only, 1,600 calls at exactly that pace would take about 32 minutes.
The 3B reader, JSON, controls, model loading and review will change total time.
Do not infer throughput from screen size. The MacBook Pro 16 hardware is
unverified. No transfer or remote run is part of this planning step.

1. After launch approval, confirm chip, GPU cores, RAM, OS, free storage,
   power mode, MLX versions and model hashes on each available machine.
   If the 16-inch machine cannot run the same Apple silicon stack, keep the
   primary comparison on the current Mac.
2. Use only old development prompts. Run two warm-ups per model, then 12
   fixed cases per model on both machines, six text and six JSON. Use three
   timed repeats, alternating model order. Compare output and token hashes,
   peak allocation, swap growth, median, p95 and elapsed batch time.
3. Prefer the 16-inch Mac for the whole core comparison if it reproduces the
   outputs and reduces median batch time by at least 20% for both sizes,
   or solves a verified memory problem. This is a proposed operational cutoff.
   If outputs differ, document the drift and use one stable host throughout.
   Never assign each model size to a different machine. Run optional 7B on
   another host only as a separately reported feasibility study.
4. Transfer only the experiment code, public inputs and manifests when
   authorized. No credentials, old working folders, personal notes, private
   archives or paid endpoints. Keep models local and untracked.

## Execution order and deliverables

1. Verify archived hashes, inspect runtime capability, perform the hardware
   check and run the diagnostic interventions. Maximum 520 historical calls
   before deduplicating identical prompts, separate from hardware timing.
2. Lock the fresh cohort and all configurations. The primary run totals
   1,600 calls. With enforcement and both extra models the ceiling is 2,800
   fresh main calls before controls. Each of the 14 possible configurations
   adds up to 60 controls including matched intact prompts, at most 840 total.
   Log actual counts and exclusions.
3. Save raw responses, parser decisions and hashes before unblinding. Generate
   blind ledgers, paired tables, uncertainty intervals and an error gallery.
4. Verify all transitions, ratios, source offsets, duplicate-source handling
   and offline replay. Test every parser branch, hidden-label isolation,
   missing rows and resume behavior. Independently review the exact local
   commit and reconcile the report with raw records before delivery.

Keep future code under `nq_generation/` and evidence under
`results/nq_generation/`. Preserve the previous runs and the live app.
Leave the isolated branch unmerged for rollback. No push or publication.
