# Series 2 · Experiment 4 · Does a verbatim quote help?

[Previous decision](../../results/nq_generation/REPORT.md#next-test) at
`d4897fc52d6be81d98eaf1543e2e5b4a809deeae`. Freeze before looking at new outputs.
Use one local M1, no private data, online model calls, app changes or deployment.
Keep the prior studies intact. Rollback is leaving this research branch unmerged.

## Population and interventions

Use 200 previously unseen public Natural Questions examples from validation
shards 05 and 06, seed `nq-quote-v1`. Reuse the previous selection, leakage
and retrieval checks across the pilot and both full historical indexes.
Keep 120 higher agreement, 40 lower agreement and 40 null cases. A null
means no gold answer on that page. A different page could still answer.
If a quota fails, stop and revisit selection before generating.

Freeze a single BM25 top five per question. Do not reveal answers or labels.
Use the prior Qwen2.5 3B explicit JSON policy and 7B original JSON policy.
The policies differ, so estimate effects **within** each generator.
Both arms get the same new 128-token cap, 4,096 input cap, greedy MLX
decoding, seed 0 and length-sorted batches of six. No forced grammar or
examples. Log length stops. The historical 48-token runs are background
only. No retries, repairs or selection between completions.

| Arm | What reaches the user |
|---|---|
| base | Valid short answer and one displayed source ID |
| check | Same base proposal, only if the other reader confirms support from the full cited paragraph |
| ask | New generation requesting an additional verbatim excerpt, with valid fields but no content checks |
| literal | Same ask proposal, only if the decoded nonblank quote occurs exactly in that paragraph body |
| verified | Same literal proposal, only if the other reader confirms support from the quote |

Allow only the requested keys with integer ID or all-null refusal. Reject
malformed JSON, duplicate keys and invented IDs. Check the quote with a
case-sensitive contiguous substring search including punctuation and spaces.
No cleaning, fuzzy search or title matches. The displayed NQ text is already
token-spaced. Record whitespace-only near misses separately. Support can
be entailed without literal answer overlap.

Cross-check 3B outputs with 7B and vice versa. Use the same question, answer,
article title and evidence rubric in both check arms. Only S passes. Keep
N, U and invalid judge responses distinct. The verifier never sees the key.
The judge varies with the generator, so compare pipelines, not verifier sizes.

## Evaluation

* Two blind readings of each unique question, answer, title and passage
  independent of the generator and verifier decisions. Hide conditions,
  rankings, references and other readings. Distinguish support for the
  actual relation, entity and time (S), insufficient or contradictory evidence
  (N), and ambiguity or partial evidence (U). Disagreement gives U.
  Independently read the **excerpt itself** for all exact quotes. The common
  outcome uses the whole paragraph in every arm. Report quote-specific
  failures even where the paragraph supports the answer.
* Primary contrast per model is verified minus base, unsupported deliveries
  out of all 200. Also count exact and supported answers out of 160, all
  supported deliveries, unclear, source identity, invalids and refusals.
  Count changed answers and losses as well as gains. Show sensitivity to
  N + U and to each ledger. Unsupported here is lack of evidence in the
  displayed source, not a claim about real-world falsity.
* Resample 10,000 whole question panels within strata, seed 0. Use 97.5%
  percentile intervals for the two primary harm changes and descriptive
  95% elsewhere. Treat lower coverage as a cost. Compare each filter with
  random withholding at identical retained counts within each stratum.
  A smaller number of errors alone does not justify deployment.
* A candidate for a further test should have an adjusted upper harm bound
  below zero, retain at least 90% of baseline exact supported answers by
  count, and have no delivered answer on empty panels. These are research
  thresholds, not a deployment rule. Check verified vs check directly to
  assess the added value of requesting quotes.
* Repeat both generation requests on 20 empty panels and 20 matched
  intact/removal pairs per model. Drop all accepted positions without
  renumbering. Use count-neutral wording on all controls. Flag every
  non-refusal on empty input. Controls can overlap and do not affect
  main scores. A valid alternative source may remain after removal.
* Replay both generation and verification from stored raw outputs. Verify
  case and prompt hashes, source offsets, token streams, missing/duplicate
  rows, quote provenance, paired counts and intervals. Run narrow tests,
  the repository regression suite and an independent read-only review of
  the final local commit. Keep models, full indexes and parquet out of Git.
