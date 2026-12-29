# Experiment 10 · Can we find better citations after answering?

[Results by model and search](results/posthoc/REPORT.md) · [Offline viewer](results/posthoc/review.html) · [Exact scores](results/posthoc/metrics.json)

**Keeping the same answers and reassigning citations raised the joint score from 18 to 28 out of 60.** For the 3B reader with Hybrid search, ten questions improved and none regressed. The answer text matched on 28/60 throughout. The improvement reached the ceiling for joint passes on this familiar synthetic fixture. Three answers still missed a second sentence inside the right note, leaving **25/60** with both the text and the exact sentences.

| 3B Hybrid | Exact notes /60 | Text + exact notes /60 | Text + both notes /12 | Text + exact sentences /60 |
|:--|--:|--:|--:|--:|
| Original references | 43 | 18 | 0 | 14 |
| First matching span | 27 | 20 | 0 | 17 |
| Second pass by the same reader | 42 | 19 | 0 | 11 |
| Linked selection using question and answer | 36 | 28 | 8 | 25 |

The second pass fixed just one joint failure in this setting. Under BM25, 3B went from 17 to 20 with a second pass and to 27 with Linked. Hybrid 1.5B went from 10 to 11 and 18 respectively. With BM25 it went from 10 to 13 and 17. These are repeated tests of the same questions. All 306 new local calls concern citation selection, including the deletion controls. This experiment keeps the original citation request in the **first** generation. Generating answers with no citation request at all could produce different text.

### Why the source-only score fell

Of the 28 strict answer matches, 18 had exact citations originally and all 28 did after Linked. On the other 32, exact citations fell from 25 to 8. That explains the overall **43 to 36** drop. Some lost citations accompanied unsupported answers. Others were useful. In [a01](results/posthoc/review.html#case=a01), *18 metres* failed to match *eighteen metres*. The original reference was right and the span check removed it. Four selection methods yielded the same nine clean refusals out of twelve.

As an additional check after inspecting the losses, apply the existing [integer spelling audit](results/posthoc/REPORT.md#integer-spelling-sensitivity) consistently. It counts 36 matching texts. Original gets 26 joint passes and Linked gets 28. A fallback for empty selections accepts a unique visible sentence after folding simple integer spellings. It adds 11 citations, including eight that recover the missing joint passes, for 36 under this alternate measure. The other three proposals lack part of the answer. Exact notes alone rise to 47/60. Strict joint passes stay at 28. On 1.5B the fallback adds references to three unanswerable questions under each retrieval method, so this adjustment also carries risk.

### Where the ten gains came from

Two single-note answers already had the right text. A literal span search fixed the sources for [b04](results/posthoc/review.html#case=b04) and [b21](results/posthoc/review.html#case=b21). All eight remaining gains required two notes. The original got the text right on eight of the twelve. Finding the first mention of the answer recovered zero complete pairs. The linked selector recovered both reference sentences on all eight. It had no way to fix the four other answers.

In [a17](results/posthoc/review.html#case=a17), a cloud hides the upper platform. The weather log calls this **Veil**. A separate archive key says that Veil observations go into the **copper binder**. The original answer cited the archive key alone. The program found the word Veil in the sentence about the binder, then matched it to the sentence about the cloud. It returned both.

### Can the same method make a wrong answer look well sourced?

Yes. In [a08](results/posthoc/review.html#case=a08), the question asks where the counter is sheltered from rain. It is inside the old ticket booth. The proposal says *canopy*. The selector found a real sentence about pedestrians waiting under the canopy. For [c24](results/posthoc/review.html#case=c24), it dropped an irrelevant reference because *12 metres* was absent. The unsupported answer remained.

On the eight matching two-note answers, removing the note with the final fact left **zero** citations from Linked. Removing the connecting note left **eight** answers with citations. In a05 and c23 the selector even supplied a substitute second note. A quoted answer can survive the loss of its justification.

### Additional check after seeing the deletion failures

We reused the 12 controlled examples from [Experiment 6](EXPERIMENT-6.md), with four combinations of link and lookup per question. For each combination we supplied the correct candidate and, separately, the contradictory candidate printed in the other lookup row. Only the frozen Linked selector ran here. No reader produced these choices. It returned the two expected note IDs for **48/48 correct candidates and 40/48 contradictory ones**. The 48 versions share 12 questions. These figures do not estimate how often a model gives a wrong answer.

For b23 the drill uses the **thistle** enclave. The table gives **90 minutes** for thistle and **45 minutes** for clover. The wrong proposal *45 minutes* produced two real quotations, one about thistle and one about clover. The word *enclave* helped connect them. Requiring the exact same environment would reject this pair. That check remains a hypothesis for fresh examples.

**Use the selector to propose evidence for inspection.** Before marking an answer as verified, check that the specific entity or condition in the first quote matches the one governing the value in the second. Neither a matching source set nor a matching quote proves what the original reader relied on.

## Protocol frozen before generating or scoring new selections

Start from local revision `7891ae0`. In [Experiment 4](EXPERIMENT-4.md), the 3B reader with Hybrid search answered eight of twelve two-note questions correctly in sentence mode. It never cited both notes. Can a separate selector recover the missing evidence with the text and retrieval held fixed? Could it also make an unsupported answer look credible?

Reuse the sentence-number arm, including its mistakes, for all 72 synthetic questions under each reader and search method. Pin both original raw logs. Strip numbered citations with the original parser. Preserve the resulting text, including empty answers and refusals. Each new selector gets only the question, proposed text and up to five original titles and numbered body sentences in retrieval order. No original citations, link metadata, case IDs, labels, examples or target count enter the decision. Skip normalized empty text or UNKNOWN with no citations. Never rewrite the answer or retry. This is a known development fixture. The method was designed with knowledge of its wording. It is not a held-out evaluation.

### Four paired conditions

- **Original** keeps the sentence references printed with the answer.
- **Literal** selects the first sentence containing the entire proposed answer as contiguous case-folded word tokens. Missing span means no selection.
- **Linked** considers each such sentence as an anchor, alone and with a sentence from another note. Represent a sentence by its words and title, dropping the fixed function words in [the selector](posthoc_run.py). A companion must add two distinct question terms and its body must share at least one term with the anchor representation outside the question and answer. Score the union of covered query terms, each worth six minus its document frequency in the visible notes. Subtract five for a second note. Prefer higher score, fewer notes, then earlier anchor and companion. This rule cannot verify entailment or recover multiple sentences within one note.
- **Second pass** asks the same local Qwen2.5 Instruct 4-bit reader to check the candidate and return the smallest complete set of bracketed sentence numbers or UNKNOWN. Parse the whole reply. Accept only positive bracketed decimal integers separated by optional whitespace, all in range. Collapse duplicates. Reject malformed replies or any invalid number as a whole and count these separately. Seed 0, greedy, batch size 16, 24 new tokens. Run unique prompts once per model, in first occurrence order.

### Endpoints

Primary comparison is Linked against Original for Hybrid 3B. Count the frozen answer matching the reference **and** the exact set of supporting notes on 60 answerable questions. Break out the 12 two-note cases and 48 single-note cases. Record gains and losses by question and a paired project-bootstrap interval using the existing resampler. Compare Literal and Second pass, repeat under BM25 and 1.5B. The four settings share questions. Never pool them as independent samples.

Report text matches, complete note coverage (extras allowed), exact notes, joint passes at the stricter sentence level, and clean refusals on the 12 unanswerable questions. Count references attached to nonmatching proposals and to unsupported questions separately. Exact text failure can include harmless formatting differences. Inspect examples. A recovered citation measures available support and says nothing about which facts caused the original answer.

### Missing evidence control

On each two-note question with both notes originally present, hide the first required note (link), then separately the second (final fact), **after** freezing the proposed answer. Keep distractors and relative order, renumber the remaining sentences. Apply the same three selectors. Labels specify deletions and scoring only. Report how often selectors still return any citation, including among initially correct texts. Separate an explicit UNKNOWN from malformed output or a skipped call. A surviving citation can support part of the answer even though the chain is incomplete. These probes measure willingness to issue references with incomplete evidence. They are outside the primary score.

### Checks and scope

Replay saved prompts and selections offline. Check for label leakage, cross-note errors, refusal handling, invalid numbers and unchanged original answers. Keep the previous artifacts intact. The new runner, reports and local logs can be removed without changing any earlier score. No private notes, external inference, publication or changes to the application.

## Reproduce

The [protocol and selector code](posthoc_run.py) were frozen in `5712e39` before decoding. Rebuild all prompts and scores on Python 3.11 or 3.14 using only the saved data and standard library.

```sh
python3 -B posthoc_score.py --check
python3 -B -m unittest -q tests.test_posthoc tests.test_posthoc_view
```

For a fresh offline run, use Apple silicon with the [pinned MLX environment](EXPERIMENT-3.md#reproduce) and both cached readers. The generator checks the files locally. It refuses to overwrite existing logs. Compare new logs with the originals because different numerical environments may give different generations.

```sh
set -e
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for size in 1.5B 3B; do
    python posthoc_run.py --models models --size "$size" --out "$OUT"
done
python posthoc_score.py --folder "$OUT"
python posthoc_score.py --folder "$OUT" --check
for size in 1.5B 3B; do
    cmp "$OUT/$size.json" "results/posthoc/$size.json"
done
```
