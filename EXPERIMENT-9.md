# Experiment 9 · Can a reader recover a rule's dates from ordinary prose?

## Protocol frozen before test inspection

Experiment 8 selected a rule from trusted fields. Here every extractor gets **only an English paragraph**. The task is to recover the first and last calendar day of a bounded rule. No policy ID, date field, question, answer key or other version is given to the extractor. A separate decision uses a question date and one or two pre-grouped versions. Retrieval and final answer generation are outside this experiment.

### Development and test

Start at local revision `803c14b`. Use 12 new synthetic pairs and six single paragraphs per split. The [development set](data/prose_dev.json) is available during implementation. The test set was written separately to the same specification and sealed before opening (SHA-256 `6cd6152fad45bfd6bd7e61239658f3444947bf87b266207f60b34d12bfc0b74c`). Its authorship brief specified the mix of date conventions and conflicts. The test wording and labels were withheld during parser and prompt development. Review gold separately after freezing, and record any defects. No tailoring to test wording. Both sets are constructed, short and English. They are not independent samples of user traffic.

Each pair has an older and newer version. Four pairs have a direct handover, four have a gap and four overlap without a priority rule. Each singleton lacks a trustworthy **complete** interval. The test requires a bounded period even where an open-ended rule could answer some real questions. Dates in the JSON outside the body are labels for scoring and building probes only. Real notes and external services are out of scope.

### Methods and endpoints

1. Pick the first two full calendar dates in print order. Reject reversed or invalid dates.
2. Use a small English parser with date expressions, local time cues, shared years and months, explicit exclusive endpoints and a veto for proposals or cancellations. It can misread context. Its vocabulary was developed on the first split.
3. Ask each cached Qwen2.5 Instruct 4-bit reader for an inclusive ISO pair or UNKNOWN. Preserve every output. The development run exposed a separator issue on 1.5B. Accept exactly two ISO dates separated by whitespace, a comma, a dash or the word “to”. Count strict space-to-space formatting separately. Reject other text, reversed ranges and invalid calendar dates. Only a literal uncited UNKNOWN earns a model refusal.
4. Try the same rules with a fallback to each model. Only when no strong pair survives, accept a model's pair if independently recoverable from adjacent date expressions after the same exclusions. A rule-level veto takes precedence.

Primary outcomes for each method are **both boundaries exactly right on 24 test paragraphs**, and **no invented interval on six inadequate records**. Report wrong intervals separately from missing ones and invalid output. Also compare each paragraph with itself after prepending one irrelevant sentence dated 18 August 2029 about scanning the copy. Report changes, gains and losses. The date is deliberately later than the policies. The first-two control can reject rather than return a backwards range. These repeated stimuli are not independent examples.

### From intervals to sources

On the plain test paragraphs, choose a record only if every version has a resolved interval and exactly one covers the question date. Missing or invalid extraction becomes a program refusal. This can yield correct abstentions for the wrong reason, so also report resolved conflicts and unresolved cases. Compare with the same program using gold periods and with direct source selection by both readers, scored only for a single printed rank in brackets or UNKNOWN. A malformed direct reply fails. Source selection measures a routing decision, not whether a generated answer is faithful.

Give each pair one interior date exclusive to each version, then the first day of a contiguous replacement or the midpoint of the gap or overlap. Alternate printed numbers by pair. Reverse the documents while keeping their labels attached. Ask the six singleton questions once with a common date. Count correct choices for 28 answerable questions and correct abstentions for 14 other questions, requiring both orders when available. Report the 56 answerable and 22 unsupported presentations separately. Also count pairs passing both interior dates in both orders. For program selection the reversed pair necessarily reuses the same two intervals.

### Verification and limits

Pin the prompts, parser, date probes and evaluation rules before opening the held-out file. Greedy decoding, seed 0, 40-token limit, batch 16. Each model has 60 development inputs plus 60 test extractions and 78 direct decisions. Check for prompt leakage, run the offline suite, verify the viewer and rebuild from saved logs. This work is additive, with no changes to the running application. Revert the experiment commits to remove it. No push or publication.
