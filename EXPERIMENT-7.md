# Experiment 7 · Does the order of two rules change the answer?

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
