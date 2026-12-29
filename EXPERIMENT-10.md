# Experiment 10 · Can we find better citations after answering?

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
