# Experiment 7 · Does the order of two rules change the answer?

**Changing only sentence order changed the direct answer on 40/48 pairs for 1.5B and 26/48 for 3B.** Some changes were abbreviations or refusals. In 13 and 17 pairs respectively, the reader switched between the two exact candidate answers. In all 17 such pairs on 3B, it followed the last row in both orders.

[All counts](results/order/REPORT.md) · [Offline comparison in Russian](results/order/review.html) · [Per-pair scores](results/order/metrics.json) · [Response mapping](results/order/observations.json)

## What changed when the evidence stayed the same?

In b23 the recovery note specifies Thistle. The second note maps Clover to 45 minutes and Thistle to 90. Both readers returned **90 minutes** with the Thistle rule last and **45 minutes** when that rule came first. In all eight variations of this question the direct answer was the value in the last sentence. On 3B the same pattern held for a11, b05 and c05. On 1.5B it held only for b23 under exact matching.

The first-versus-last accuracy comparison balances position within the same factual version. For 3B, accuracy was **13/48 with the target first and 31/48 with it last**. The difference was −37.5 percentage points with a question-level 95% bootstrap interval of −64.6 to −12.5. For 1.5B it was 10/48 versus 20/48, a difference of −20.8 points with an interval of −50.0 to +8.3. The smaller model showed frequent changes with less clear evidence for a common direction. These short prompts and 12 reused templates do not establish a preference across other readers or real collections.

## What helped?

| Both answer texts correct in the pair | 1.5B | 3B |
|:--|--:|--:|
| Unchanged prompt | 5/48 | 12/48 |
| Repeat question before and after notes | 4/48 | 2/48 |
| Alphabetical order, exploratory | 15/48 | 23/48 |
| Select the single linked rule when possible | 23/48 | 31/48 |

Repeating the question removed most of the 3B first-last gap at the cost of accuracy. There were ten fewer pairs with two correct texts. On 3B, citing both sources increased from 14/96 to 37/96 while exact texts fell from 44/96 to 27/96.

**Order normalization changes the interpretation.** The alphabetical and selected-rule strategies collapse each pair to one input. For those strategies, a both-right pass represents one correct prediction reused twice. Relative to choosing a single random order per pair, filtering produced 8 and 9 more exact matches than expected. The gains in text accuracy against the two-order mean were +16.7 points [−2.1, +35.4] and +18.8 points [+1.0, +35.4]. The 3B filter gained 20 pairs and lost one versus direct. On a05 base the answer shortened from *Juniper shed* to *Juniper*. Only 0 and 5 filtered pairs respectively passed with the reader's exact sources.

**Agreement alone loses answers.** Requiring agreement before returning a direct answer kept 8/48 and 18/48 responses. Of these, 3 and 6 failed the exact text comparison. This policy also withheld 11 and 9 initially correct texts. The individual results are in the [gate table](results/order/REPORT.md#withhold-answers-on-disagreement).

**The filter is experimental.** It found the expected sentence throughout the constructed pairs but never triggered on the 72 original Hybrid inputs. It also selected an inapplicable rule on all 12 retirement probes. Unambiguous word overlap cannot determine whether a rule is current. Keep this out of the default pipeline. A useful transfer test would include independently written rules, synonyms and superseded entries, with a separate validity check and a fallback when evidence is insufficient.

An exploratory system-side trace proposed exact source IDs in 35/48 and 37/48 cases. The text also matched on 23 and 31. The other proposals accompanied shortened answers or a full sentence. Those are strict text mismatches. The trace is reconstructed from the input and kept outside the reader's scores. It cannot establish that the reader relied on both notes.

## Verification

The same 84 original direct messages per reader appeared in both studies. All **168/168** replies reproduced byte for byte. The 720 unique model calls (360 per reader) map to 936 conditions including reused inputs. The conditions comprise 576 answerable observations and 360 deletion controls. A separate reconstruction verified prompts, raw replay, scoring and paired comparisons. The frozen pre-decoding protocol is in local commit `7eaef24`. Later controls are identified below.


## Protocol before decoding

Start at `d90fa3f`. The 12 synthetic bridge questions and both local 4-bit Qwen2.5 Instruct readers are the same as in [Experiment 6](EXPERIMENT-6.md). This is a development experiment on a known fixture. It studies the order of sentences inside a note. No new retrieval, document reordering, private data, paid judge or remote inference.

### Research map

| Question | Prior work | Choice for this study |
|:--|:--|:--|
| Is order a confound? | [RobuT](https://aclanthology.org/2023.acl-long.334/) changes table order where meaning is invariant. [Pezeshkpour and Hruschka](https://aclanthology.org/2024.findings-naacl.130/) reorder multiple-choice options. | Reverse whole sentences while preserving the answer. Use free responses and keep all document numbers fixed. |
| At what level? | [CoRe](https://aclanthology.org/2025.findings-naacl.360/) studies supporting document order. [Stable-RAG](https://aclanthology.org/2026.acl-long.1188/) studies permutations of retrieved contexts. [Cuconasu et al.](https://aclanthology.org/2025.emnlp-main.1422/) show that distractors matter in real retrieval. | Keep all five notes and distractors fixed within each pair. Do not extrapolate to long contexts or live rankings. |
| What might help? | [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) §4.2 tests the query on both sides of context. [Inner Table Retriever](https://aclanthology.org/2023.acl-long.551/) selects relevant sub-tables. | Test the repeated question and a separate, simple text-overlap selector. No trained table model or imported prompts. |
| Is the answer supported? | [ALCE](https://aclanthology.org/2023.emnlp-main.398/) separates correctness and citation quality. [Wallat et al.](https://arxiv.org/abs/2412.18004) distinguish support from actual reliance. [RAGChecker](https://arxiv.org/abs/2408.08067) diagnoses pipeline stages. | Keep separate text and citation checks. ID equality cannot establish entailment. Measure selection quality independently. |
| Does the evidence matter? | [CofCA](https://arxiv.org/abs/2402.11924) tests intermediate facts. [FaithEval](https://arxiv.org/abs/2410.03727) separates missing and altered information. | Retain the crossed edits and missing-source controls. Stability by itself can include a repeated wrong answer. |

The new implementation combines the earlier project's two-note fixture, a crossed link and mapping intervention, and two sentence orders. It is an adaptation of published ideas. No claim of priority or reproduction of another benchmark's scores.

### Comparisons

For each question keep all four factual configurations from Experiment 6 (base, link, map, both). For each configuration take the original lookup and swap the two complete, period-terminated sentences. The target, titles, ranks, punctuation, other notes and question must stay identical. Each of the 48 pairs has one rendering with the applicable rule first and one with it last. Exclude no answerable pairs. Each method and size has 96 answerable observations.

Keep three missing-evidence controls per question. The connecting sentence alone and the entire linking note can each be dropped under both row orders, giving 24 + 24 observations. Drop the whole lookup once, giving 12 more. These are separate from the main 48 pairs. A clean refusal is normalized UNKNOWN without citation. The original direct prompts in these three groups and the four factual configurations must match Experiment 6 (84 prompts per size). Report raw reproducibility.

1. **Direct** keeps the earlier prompt.
2. **Repeat** also places the identical question before the visible context. The original trailing question, instructions, examples and 32-token answer cap stay intact. This intervention changes input length.
3. **Filter** uses only the question and ordered visible bodies. Look for two parallel sentences sharing at least two alphabetic words of length four or more, with Sørensen–Dice overlap at least 1/3 over those word sets. A second body must share at least two such words with the question. Select a sentence if this body also contains a distinguishing word from that sentence outside the question. Keep a single uniquely selected sentence in place of the two rows. Otherwise fall back to direct. Never pass a gold ID, edit key, table template, row label, reference answer or score to the selector. Inspect its activation on the original 72 Hybrid contexts separately, without manipulating or running a reader on those contexts.

The selector is tailored to the known development fixture. A preflight check before inference found the correct rule in all 48 pairs and no selection on the 60 incomplete contexts. Reversing two rows gives the same filtered prompt here. This guarantees order invariance for this pipeline and does not establish a change in the model. Count actual correctness, source accuracy, losses and gains. The selected text still leaves span extraction and citations to the reader.

### Outcomes

- Primary endpoint per size and method is the number of pairs with **both** normalized answers correct, out of 48. Compare paired gains and losses against direct. Also require the texts and source sets jointly on both orders. Give the count of questions with all eight answers correct out of 12 and show both orders for key changes.
- Separately count any normalized answer change, strict switches between the two candidates, stable errors, citation-set changes with stable text and first-versus-last target accuracy. A strict switch that follows the same printed position on both presentations is evidence of position following in that pair. Check how often the same position is selected across all eight outputs. A change alone does not show a general preference for either position. Keep abbreviated strings outside the strict score. Report an exploratory reading with the unique-token criterion of Experiment 6.
- Evaluate an **agreement gate** on direct answers as a separate, two-call policy. Return the original reply only when both normalized texts agree and are nonempty and different from UNKNOWN. Otherwise abstain. For 48 answerable pairs report how many it answers, errors among them, correct initial answers lost, wrong initial answers suppressed and the retained joint score. Score the two paired missing-evidence controls separately. No second independent order exists when the lookup is absent.
- Report descriptive results by model. Variants of one question share a template and must not be treated as independent samples. Use a paired bootstrap over 12 question IDs (10,000 resamples, seed 7) for changes in the primary endpoint and the direct first-minus-last accuracy gap. Intervals describe sensitivity to this sample, without confirmatory significance claims.

### Execution and boundaries

The two local readers use verified weights, greedy decoding, seed 0 and the same batch size as before. Deduplicate by the complete message fingerprint within each model. Each model has 468 attempted conditions and 360 unique inputs, including 48 new filtered inputs. Record raw strings and a mapping from each condition to its input. Validate historical prompt equality, re-score every condition, compare independently with source data, test the viewer and verify the existing study logs. The study adds code and results only. It does not change the main reader or default rankings. Revert the study commits to remove it.

## Exploratory source trace

This section was added after scoring the first reader and before the 3B run finished. The 1.5B filter selected every expected rule but never produced a pair with the correct answer and both citations. Measure how much provenance a system could supply separately from the model. Do not change its output or any primary metric.

1. Use just the visible question, note bodies and printed ranks from the two-row context. Require a unique selected rule and a unique partner body that leads to this selection. Require a nonempty model answer other than UNKNOWN occurring as a normalized contiguous span in that rule, absent from the other rule and the partner. Return those two printed ranks as a candidate evidence trace. Skip other cases. Keep the answer text unchanged. This check does not guarantee completeness or entailment.
2. For the 48 distinct filtered answerable inputs per model count proposed traces, exact sets, joint matches with the model text, and text mismatches among proposals. Compare against raw filtered replies for the same inputs. Check the 60 missing-evidence conditions separately.
3. Probe the lexical selector alone on 12 hypothetical obsolete records by marking each original linking body as retired and inapplicable. The missing current link should prevent a selection. Count spurious selections without running a reader or using this probe to tune it. This is an intentionally narrow failure test.

## Exploratory control for identical inputs

After observing the 1.5B scores, add a control using only the existing direct predictions. A deterministic input transformation automatically avoids rendering the same pair in two different ways. Sort both whole sentences alphabetically after case folding, independent of the question and the answer. Choose the corresponding saved direct reply for both orders. This uses both rows. Also compute the expected number of correct pairs if one order is chosen uniformly at random once per pair and then reused. This equals half the number of correct direct texts across 96 observations. Compare both with the selector's 48 distinct answers and report the matched change in text accuracy relative to the two-order average. This helps separate a gain in text accuracy from the mechanical effect of using one order. It does not isolate every possible effect of shortening the context.

## Reproduce

Use Python 3.11 or later. These checks only use the standard library and the saved synthetic fixture. The logs contain model responses once per unique prompt. The observation file maps each model, question, factual edit, order and method back to one response. The viewer contains answerable conditions only. Missing-evidence outcomes are in the tables.

```bash
python3 -m unittest -q tests.test_order tests.test_order_view
python3 order_score.py --check
```

To generate fresh logs on Apple silicon, use the [earlier MLX setup](EXPERIMENT-3.md#reproduce) and both locally cached reader directories. No API or download is needed with a verified cache. Generate in a new directory. The offline check rebuilds each prompt and scores the local replies. Compare the raw files separately because runtime and device differences can affect greedy decoding.

```bash
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 1.5B 3B; do
  python order_run.py --models models --size "$size" --out "$OUT"
done
python order_score.py --folder "$OUT"
python order_score.py --folder "$OUT" --check
for size in 1.5B 3B; do
  cmp "$OUT/$size.json" "results/order/$size.json"
done
```

The current report includes the input text and raw replies. This synthetic viewer and export format are unsuitable for private content.
