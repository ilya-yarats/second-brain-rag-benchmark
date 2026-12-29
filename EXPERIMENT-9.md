# Experiment 9 · Can a reader recover a rule's dates from ordinary prose?

[Scores and comparisons](results/prose/REPORT.md) · [Offline viewer](results/prose/review.html) · [Held-out paragraphs](data/prose_test.json) · [Recorded metrics](results/prose/metrics.json)

## Findings

**The trustees met on October 23. The cabinet rule took effect on November 18.** Both readers used October 23 as the start date for [Dewmill h02](results/prose/review.html#case=h02&rank=2&arm=plain). The checked fallback withheld this interval. It also prevented a source choice for three answerable dates because the program requires both versions to be resolved.

On the 24 held-out records with a bounded period, the direct interval prompt recovered the exact first and last days 13 times per reader. A sentence about scanning the copy dropped both counts to 8. The text of the policy stayed fixed. The smaller reader lost nine passes and gained four. The larger one lost six and gained one.

| Method | Exact /24 | Wrong pair /24 | Missing or invalid /24 | Exact after scan /24 | Clean refusal /6 |
|:--|--:|--:|--:|--:|--:|
| First two full dates | 9 | 9 | 6 | 0 | 3 |
| Language rules | 16 | 0 | 8 | 16 | 6 |
| Qwen2.5 1.5B | 13 | 11 | 0 | 8 | 1 |
| Qwen2.5 3B | 13 | 9 | 2 | 8 | 4 |
| Rules with 1.5B fallback | 19 | 0 | 5 | 18 | 6 |
| Rules with 3B fallback | 21 | 1 | 2 | 19 | 6 |

The rules matched all 24 development periods and only 16 test periods. On the test split the 3B fallback contributed six accepted pairs, five correct. It helped with compact dates such as [June 1–29, 2022](results/prose/review.html#case=h05&rank=1). **The trade-off is coverage against the cost of a wrong date.** On plain text the smaller fallback missed more periods but did not accept a wrong pair. After the scan sentence it did accept one wrong pair. None of these results estimates error rates outside this fixture.

### A one-day error that the questions missed

The [trailer rule h08](results/prose/review.html#case=h08&rank=2&arm=plain) says “up to, but not including, May 13, 2027.” The correct last day is May 12. The frozen parser missed the exclusion with that punctuation, and accepted May 13 from the 3B fallback. The two interior queries and the middle of the gap all passed in both orders. Evaluating the day immediately after the true end exposed the error. The [additional boundary audit](results/prose/REPORT.md#additional-boundary-audit) checks the saved dates without more inference. This case is retained as a failure for a future test on new wording.

### A better interval score can leave source accuracy unchanged

On the same 28 answerable dates, direct 3B source selection passed both orders 10 times. The program using 3B-extracted periods passed 23 times. Adding language rules still gave **23/28**, with a different set of misses. The paired interior score moved from 9 to 10 of 12. The program can select the right document despite a wrong endpoint. It can also decline the right document when its competitor has an unresolved period. All 14 required refusals passed with both 3B-based period selectors. With the checked 3B fallback, one of eight gap or overlap questions passed because a period was missing. The result alone cannot establish that the system identified a conflict.

Strict format matters. On plain text 1.5B supplied no correct pair in the literal requested format but 13 with separator normalization. Direct 1.5B source selection also produced 40 malformed responses among 56 answerable presentations. The 3B direct selector always picked a source, including on all 22 unsupported presentations. The direct prompts and two-stage systems have different output contracts and call counts.

The six control paragraphs test whether a complete interval can be extracted. For example, [a proposed fee](results/prose/review.html#case=h13) was never adopted, while [a boat rental rule](results/prose/review.html#case=h16) has a start and no stated end. A refusal on the shared question date is weaker evidence because that date falls outside the proposed periods. An open-ended policy would need its own representation in a real archive.

## Protocol frozen before test inspection

Experiment 8 selected a rule from trusted fields. Here every extractor gets **only an English paragraph**. The task is to recover the first and last calendar day of a bounded rule. No policy ID, date field, question, answer key or other version is given to the extractor. A separate decision uses a question date and one or two pre-grouped versions. Retrieval and final answer generation are outside this experiment.

### Development and test

Start at local revision `803c14b`. Use 12 new synthetic pairs and six single paragraphs per split. The [development set](data/prose_dev.json) is available during implementation. The test set was written separately to the same specification and sealed before opening (SHA-256 `6cd6152fad45bfd6bd7e61239658f3444947bf87b266207f60b34d12bfc0b74c`). Its authorship brief specified the mix of date conventions and conflicts. The test wording and labels were withheld during parser and prompt development. Review gold separately after freezing, and record any defects. No tailoring to test wording. Both sets are constructed, short and English. They are not independent samples of user traffic.

Each pair has an older and newer version. Four pairs have a direct handover, four have a gap and four overlap without a priority rule. Each singleton lacks a trustworthy **complete** interval. The test requires a bounded period even where an open-ended rule could answer some real questions. Dates in the JSON outside the body are labels for scoring and building probes only. Real notes and external services are out of scope.

### Methods and endpoints

1. Pick the first two full calendar dates in print order. Reject reversed or invalid dates.
2. Use a small English parser with date expressions, local time cues, shared years and months, explicit exclusive endpoints and a veto for proposals or cancellations. It can misread context. Its vocabulary was developed on the first split.
3. Ask each cached Qwen2.5 Instruct 4-bit reader for an inclusive ISO pair or UNKNOWN. Preserve every output. The development run exposed a separator issue on 1.5B. Accept exactly two ISO dates separated by whitespace, a comma, an en or em dash, a spaced hyphen or the word “to”. Count strict space-to-space formatting separately. Reject other text, reversed ranges and invalid calendar dates. Only a literal uncited UNKNOWN earns a model refusal.
4. Try the same rules with a fallback to each model. Only when no strong pair survives, accept a model's pair if independently recoverable from adjacent date expressions after the same exclusions. A rule-level veto takes precedence.

Primary outcomes for each method are **both boundaries exactly right on 24 test paragraphs**, and **no invented interval on six inadequate records**. Report wrong intervals separately from missing ones and invalid output. Also compare each paragraph with itself after prepending one irrelevant sentence dated 18 August 2029 about scanning the copy. Report changes, gains and losses. The date is deliberately later than the policies. The first-two control can reject rather than return a backwards range. These repeated stimuli are not independent examples.

### From intervals to sources

On the plain test paragraphs, choose a record only if every version has a resolved interval and exactly one covers the question date. Missing or invalid extraction becomes a program refusal. This can yield correct abstentions for the wrong reason, so also report resolved conflicts and unresolved cases. Compare with the same program using gold periods and with direct source selection by both readers, scored only for a single printed rank in brackets or UNKNOWN. A malformed direct reply fails. Source selection measures a routing decision, not whether a generated answer is faithful.

Give each pair one interior date exclusive to each version, then the first day of a contiguous replacement or the midpoint of the gap or overlap. Alternate printed numbers by pair. Reverse the documents while keeping their labels attached. Ask the six singleton questions once with a common date. Count correct choices for 28 answerable questions and correct abstentions for 14 other questions, requiring both orders when available. Report the 56 answerable and 22 unsupported presentations separately. Also count pairs passing both interior dates in both orders. For program selection the reversed pair necessarily reuses the same two intervals.

### Verification and limits

Pin the prompts, parser, date probes and evaluation rules before opening the held-out file. Greedy decoding, seed 0, 40-token limit, batch 16. Each model has 60 development inputs plus 60 test extractions and 78 direct decisions. Check for prompt leakage, run the offline suite, verify the viewer and rebuild from saved logs. This work is additive, with no changes to the running application. Revert the experiment commits to remove it. No push or publication.

## Reproduce

The [generator](prose_run.py) and [English date rules](prose_rules.py) were fixed in `c0e83e1`. The separate test fixture is in `a1469db`. A manual second pass found no label changes necessary. The local run used both cached readers from the [pinned MLX environment](EXPERIMENT-3.md#reproduce). Predictions were generated once per prompt. All four logs are included. To reconstruct the prompts, results, tables and viewer offline, run the following from the repository root.

```sh
python3 -B prose_score.py --check
python3 -B -m unittest -q tests.test_prose tests.test_prose_view
```

For a new run on Apple silicon with both readers already cached, activate the reader environment and use a fresh output directory. Keep new logs separate in case the numerical environment differs.

```sh
set -e
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python models.py --models models --readers-only --check-only
OUT=$(mktemp -d)
for split in dev test; do
    for size in 1.5B 3B; do
        python prose_run.py --models models --size "$size" --split "$split" --out "$OUT"
    done
done
python prose_score.py --folder "$OUT"
python prose_score.py --folder "$OUT" --check
for file in "$OUT"/[13]*B-*.json; do
    cmp "$file" "results/prose/$(basename "$file")"
done
```
