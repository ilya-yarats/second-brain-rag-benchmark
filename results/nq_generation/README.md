# Series 2 · Experiment 3 · Generation and abstention

[Prespecified experiment](../../docs/plans/nq-generation.md) · [Previous study](../nq_200/REPORT.md)

## Execution choices frozen before fresh inference

Run all four pinned 4-bit readers. No verifier, reranking, retries, answer repair
or selected "best prompt". Main scores use the strict parser. Qwen's grammar
is a separate condition, with the same JSON prompt and fixed key order during
decoding. Allow two nulls or a nonblank string and a single ID. An absent
ID is still broken. A 48-token stop is reported independently of validity.

Use a single host for all main cells, in six-request microbatches sorted
by grammar, prompt length and request hash. Preserve batches on resume.
Device timings use the separate single-request path, with 12 historical
prompts and two warmups. Record completion latency from batch start and
attribute equal shares of each batch's wall time to its members for cost.
Do not compare these numbers directly to the old sequential study.

Use the two independent readings of the top-ranked accepted passage for
each historical hit and apply the same test to fresh hits. Judge a unique
(question, proposed answer, displayed title, paragraph) once per ledger.
Hide stage, scores and reference status. S requires the specific relation,
entity, scope and time to follow from the passage at the snapshot. N covers
a mismatch or insufficient evidence. U covers material ambiguity or partial
support and all disagreements. Keep all three outcomes visible. The primary
measure requires S and normalized exact agreement on a reference case.
Count unsupported delivery as N and also show the N + U sensitivity.
Any output other than a valid refusal on an empty panel is flagged for
inspection, including broken IDs and malformed responses.

The text prefix analysis accepts one initial or final ID only. For an
exploratory count of format loss, also inspect a leading complete JSON object
followed by prose, unambiguous integer answers with valid source IDs and
leading cited lines with extra prose. Require independent support and exact
agreement before describing a rescued exact answer. Never add these
cases to strict totals. Track aliases and equivalent dates separately.
Resample paired questions in the three original strata. The decision limits
are those in the plan. Do not retune on this sample.

## Attribution

The [same data attribution and share-alike terms](../nq_200/README.md#attribution)
apply to the NQ-derived material and adapted annotations here. Credit Google
Research, Kwiatkowski et al. (2019), [Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/),
and the Wikipedia contributors identified by each article revision in
[passages](passages.json) and the [key](key.json). Each history lists its
contributors. [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Adaptations include filtering, markup removal, token spacing, deduplication,
normalizing votes, new evidence judgments and measurements. The additional
readings are separate from the original NQ annotations.
