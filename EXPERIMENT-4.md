# Experiment 4 · Can a reader point to the evidence?

[Full tables](results/pointers/REPORT.md) · [Compare a question across all three studies](results/pointers/review.html) · [Resolved quotes](results/pointers/evidence.json)

**The overall score improved for 3B even as the model lost its two-source successes.** With either search method, it answered eight of the twelve two-source questions correctly in sentence mode. It never selected evidence from both required notes. Both notes were available on 11 of 12 questions per method. Returning a quote verbatim by construction solves the copying problem and leaves the evidence choice to the reader.

| Reader and search | Joint /60 | Single-note joint /48 | Two-note joint /12 | Answer and exact sentences /60 | Clean refusals /12 |
|:--|--:|--:|--:|--:|--:|
| 1.5B BM25 | 14 → 10 | 14 → 10 | 0 → 0 | 5 | 7 → 6 |
| 1.5B Hybrid | 16 → 10 | 16 → 10 | 0 → 0 | 4 | 8 → 7 |
| 3B BM25 | 13 → 17 | 8 → 17 | 5 → 0 | 15 | 10 → 7 |
| 3B Hybrid | 10 → 18 | 9 → 18 | 1 → 0 | 14 | 9 → 9 |

Arrows compare direct note numbers with sentence numbers. Joint requires the answer and exact parent notes under both prompts. Only the sentence prompt can be checked for exact sentence IDs. On 3B Hybrid the all-case change on answerable questions was +13.3 percentage points (95% paired project bootstrap interval +5.0 to +21.7). The primary two-source change was −8.3 points (−25.0 to 0.0). In BM25 the corresponding changes were +6.7 (−3.3 to +16.7) and −41.7 (−66.7 to −16.7). Treat these as exploratory intervals on 12 synthetic projects.

**IDs are local to a prompt.** With 3B Hybrid, 54 of 60 answerable cases contained at least one valid reference and no invalid references in both numbering schemes. Just 33 of those 54 retained the same sentence set. On b23 the response was `12 metres [3]` twice. The first [3] led to a sentence specifying 90 minutes. The new [3] led to a different sentence about integrity checks. On a17, 1.5B Hybrid switched from [7] to [9] to select the same sentence about a copper binder. Both answers missed the separate linking fact.

After inspecting b23 we also applied the [lexical integer check](results/pointers/REPORT.md#exploratory-numeric-check-on-copied-sentences) to the copied sentences. This diagnostic leaves the main scores untouched. An answer can fail the check even with a correct parent note, and a repeated number may refer to the wrong quantity.

## How the three follow-ups fit together

The first benchmark separated finding the right notes from answering with the right sources. In the follow-up, keep retrieval fixed and look at three decisions made after retrieval.

1. [Select first](EXPERIMENT-2.md). A selector can discard evidence before the reader gets to answer. With Hybrid 1.5B, joint passes fell from 16/60 to 7/60. In four selected two-note cases, giving the reader both reference sentences yielded four correct answers with just one source each.
2. [Ask for a quote on each step](EXPERIMENT-3.md). A reader can return the right answer and note numbers but quote the headers. Hybrid 3B did this on b17. The strict JSON contract also rejected many outputs.
3. **Point to a sentence, then copy it in code.** Preserve full input and avoid a second generation. A deterministic lookup can guarantee where a quote came from. Whether the reader selected sufficient evidence remains an empirical question.

Keep the existing experiment numbers and historical logs intact. This study is the third part of the follow-up.

## Plan fixed before generation

Source revision `f8733e5`. Use only the synthetic fixture. Repeat the same five notes, titles and order for each of the original 72 questions under BM25 and Hybrid. Keep the two searches separate. Use both pinned local Qwen2.5 Instruct readers (1.5B and 3B, 4-bit) with greedy decoding and a 32-token cap. No API calls, repairs, retries or prompt tuning after inspection. No question types, answers, required source counts or evidence labels in the inputs.

Run all four prompts per question, method and model. Keep each group of four in the same batch. Store raw outputs, prompt fingerprints and the exact number-to-sentence map.

| Condition | What changes |
|:--|:--|
| Direct | Replay the original whole-note prompt. Compare byte-for-byte to Experiment 3 and use this fresh run as the paired baseline. |
| Sentence IDs | Put one bracketed number on each sentence, starting at 1 across the five notes. Keep titles and the original examples. Ask for the answer and supporting sentence numbers in one pass. Resolve the numbers locally to exact body text and parent notes. |
| Relabeled IDs | Repeat the sentence prompt with a deterministic permutation of the numbers. Preserve sentence and note order, content, examples and instructions. Check whether selected evidence survives the change. |
| Swapped examples | Keep the direct prompt and replace only cobalt blue with ivory prism and 12 metres with 47 litres. The new phrases are absent from this corpus and have matching token counts. Check whether answers track the example. |

**Primary comparison.** For each reader and search method, compare the answer plus exact note set on the 12 two-source cases, Sentence IDs versus Direct. Keep the original normalized text and bracketed-rank parser. Reject invalid ranks for exact sets. Also require the exact reference sentence set for the stronger sentence-level result. The reference key can be one of several plausible annotations. A copied sentence is verbatim by construction and can still be irrelevant.

**Secondary checks.** Report the 60 answerable, 48 single-note and 12 unanswerable cases separately. Keep missing and invalid citations in the denominator. Measure text, complete and exact note sets, joint passes, coverage of every reference sentence, exact sentence sets, correct uncited UNKNOWN, and paired gains and losses. Use project resampling for the primary contrast. For relabeling, distinguish empty agreement from nonempty evidence stability. For demonstration changes report unsupported example matches on all 72 cases, including changes from one example to its replacement. An overlap alone cannot identify the cause.

This is a development set used repeatedly. Never add denominators across retrievers, models or experiments. Interpret the sentence comparison as the effect of the whole prompt change, including numbering, segmentation and instructions. Preserve negative outcomes. To roll back the local study, revert the new commits on the feature branch. No change to the historical benchmarks is needed.

## Additional probe chosen after inspecting 1.5B

On c24 the direct response matched 12 metres and the swapped response matched 47 litres for both methods on 1.5B. The five notes describe a silver thread on an embroidered map but never specify the length of the route. Changing two examples together leaves several possible explanations.

Before this probe, fix eight combinations for c24. Cross the first example (cobalt blue or ivory prism), number (12 or 47) and unit (metres or litres). Keep the same brackets and numbers, verify equal token lengths, run both models and methods, and retain every result. The original and fully swapped corners also check repeatability. No other question is in this factorial comparison.

Separately remove the entire examples block for all 12 questions without an answer, preserving the instruction to abstain. Compare clean refusals with the fresh direct arm. Selecting this subset uses labels only to define eligibility. No label goes into a prompt. This control cannot measure the effect of removal on answerable questions. Neither probe enters the primary comparison.

### Results of the probe

The example swap tracked the full answer phrase on c24 with both models and both search methods. In the separate follow-up, every one of the eight combinations per model and method returned the number and unit from the second demonstration, sometimes with different citations. This is repeated evidence about **one deliberately selected question**. In the main 72-question comparison the only other tracked switch was a02 with Hybrid 3B. There the right answer, *leading axle*, was in the first note. Changing the examples shifted *cobalt blue* to *ivory prism*.

Removing the examples made 1.5B return UNKNOWN for c24 under both searches. 3B returned a bare `[3]` under both searches. On all twelve unanswerable questions, clean refusals rose from 8 to 9 for Hybrid 1.5B and from 7 to 9 for BM25 1.5B. They fell from 9 to 6 and from 10 to 6 respectively for 3B. The removed block also contained an example of UNKNOWN. The results cannot isolate which line helped or hurt. All 288 fresh direct responses matched the prior raw outputs.

### Practical implication

Keep the original direct prompt as a comparison whenever changing the citation format. For evidence that depends on two notes, check each required fact separately and inspect the actual sentence reached by a number. Treat numbers in demonstration prompts as test inputs worth varying. A useful next test would hold out new projects and vary only the examples while retaining the UNKNOWN demonstration.

## Reading the outputs

A printed number is local to one prompt. Map it through that response's lookup table before comparing sources. For example, `A12.1` identifies the first sentence of note A12 even when the printed number changes. Repeated citations to one sentence count once. The [quote export](results/pointers/evidence.json) contains the parsed answer, lookup status and the verbatim body of every resolved sentence. The resolver has no access to the expected answer, note labels or sentence key. Invalid numbers never create quotes. When valid and invalid numbers are mixed, the invalid reference prevents exact credit.

Score text with the original normalized token check and ranks with the original bracket parser. A missing citation may still earn text credit. Completeness permits extras and exactness excludes them. For sentence arms, collapse the resolved IDs to their parent notes to make the original joint comparison. Also compare the actual sentence sets with the frozen annotation from Experiment 2. A sentence joint pass needs both a text match and the exact sentence set. A parent-note hit can point at a completely different sentence. Only UNKNOWN with no citation counts as a clean refusal.

For the relabeling control, place every original number into a deterministic cycle based on the context and its original position. Every number moves, even if the first few sentences have identical lengths. The note order, titles, sentences and instructions stay fixed. Report stability only when both outputs have nonempty valid sets. Report the count of such pairs against the entire answerable set, and count two empty selections separately. A high conditional rate may describe very few cases.

For the example control, compare the normalized answer with each full example phrase. Exclude phrases present in the five titles or bodies. A tracked switch requires both an unsupported original example and its corresponding replacement on the very same question and context. The original example ranks remain fixed. Looking at identical strings only can miss other prompt effects.

## Reproduce

Read the [full tables](results/pointers/REPORT.md), [machine-readable counts](results/pointers/metrics.json) or the [offline case viewer](results/pointers/review.html). The viewer uses the actual logs from each experiment. The selection tab always uses 1.5B because Experiment 2 had only that reader. The two JSON responses come from Experiment 3's strict parser. The remaining tabs use Experiment 4 only.

Check the archived experiments without a network connection or models using Python 3.11+ and the standard library.

```bash
python3 -m unittest -q
python3 passage_score.py --check
python3 citation_score.py --check
python3 pointer_score.py --check
```

For fresh runs, use the [pinned Apple silicon environment](README.md#run-retrieval-and-generation-from-scratch) and the [same two verified readers](EXPERIMENT-3.md#reproduce). The following commands assume the assets are already present. The first line verifies them without downloading anything.

```bash
python models.py --models models --readers-only --check-only
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
OUT=$(mktemp -d)
for size in 1.5B 3B; do
  python pointer_run.py --models models --size "$size" --out "$OUT"
  python pointer_run.py --models models --size "$size" --probe --out "$OUT"
done
python pointer_score.py --folder "$OUT"
python pointer_score.py --folder "$OUT" --check
```

Each model produces 576 main responses and 40 additional responses, including the two repeated corners of the c24 probe per search method. The runner checks the local model assets and refuses to overwrite a previous trace. The scorer reconstructs every prompt, rank map and context, verifies all row and metadata fields, and compares the historical controls. Offline tests pin the archived raw files. Fresh decoding can differ across runtime versions or devices.
