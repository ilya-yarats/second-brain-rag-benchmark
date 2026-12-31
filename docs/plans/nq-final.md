# Study 7 · Frozen full-pipeline transfer test

[Release scope and retrieval selection](nq-v2-release.md) · [Roadmap](../ROADMAP.md)

## Population

Before any final inference, use the first four training shards of the
same pinned public Natural Questions release (add the fifth only if
needed for fixed quotas). Reserve 400 with one nonempty short span and an
indexed top-level paragraph, 100 with neither an annotated long passage
nor short answer. No yes/no or multi-span questions. The NQ train split
has one annotation per example. A null is page-specific. This sample is
unused in these studies, not a hidden benchmark or evidence that the
models have never seen the queries.

Use the hash order of `nq-final-v1|<NQ id>`, answer then null. Exclude
prior titles, example IDs, revisions and paragraph texts from studies
1–4, plus query pairs at token-set Jaccard ≥0.85 against earlier questions
or within the new set. Study 5 reused 4. One page per question. Fill
1,868 pages including these 500 with independent order
`nq-final-corpus-v1|<NQ id>`. Keep eligible paragraphs of 16–180 tokens
and the displayed first locator per unique body. Check source positions
against the raw data. No substitutions for hard questions or search failures.

## One comparison, two changes

Use the same four-bit local Qwen2.5 7B original JSON policy as 2.4 and
the other reader (Qwen2.5 3B) for a full paragraph check. Top five
paragraphs in ranking order, same title and body strings, native template,
seed zero, greedy MLX, length-sorted microbatches of six, 4,096 input
tokens, at most 128 output tokens and five for verification. No examples,
extra retrieval, retries or output repairs. Valid answers require a
nonempty short string and one displayed integer source. All-null JSON is a
refusal. Keep malformed answers and invalid IDs separate. Only S passes.

| Arm | Retrieval | Check |
|---|---|---|
| Baseline | BM25 | No |
| Search | Selected alternative from study 6 | No |
| Check | BM25 | Full paragraph |
| Combined | Selected alternative | Full paragraph |

Deduplicate identical messages per model. Never show labels to models.
Compare all six retrieval rankings on the new sample without reselection.
Include 50 empty controls from the first 50 reference questions by hash,
count-neutral wording. Report raw behavior and deliveries separately.
No ID can pass empty validation. Exclude controls from main results.

## Support and analysis

Blind each distinct question, proposed answer, title and cited body twice
with the same S/N/U rubric as 2.4. No conditions, ranks, machine verdicts,
references or other readings. N requires both to judge evidence insufficient
or contradictory, S requires both to confirm the exact relation, everything
else is U. Retain both original grades with reasons. These are research
ratings and the assessors need not be statistically independent.

Primary test is Combined minus Baseline on unsupported deliveries over all
500 questions, two-sided exact paired sign test (McNemar conditional test)
at .05. Count claim support separately from exact normalized short answers
and reference location. Report new and prevented failures, gains and losses
of exact supported answers over 400, unresolved deliveries, N+U, risk per
delivery, sensitivity to each ledger, and coverage-matched random retention
within each stratum. Use 10,000 paired question bootstraps within strata
(seed zero) for descriptive 95% count intervals. No inference about a
population improvement from secondary comparisons. Record timing separately.

Retain the roadmap gates for Combined relative to Baseline by observed
counts. Require at least 50% fewer unsupported, at least 90% as many
exact supported, 85% annotated hit@5 for selected retrieval, zero empty
deliveries and successful offline replay under local privacy constraints.
Do not promote on a failed gate. Even a pass warrants external validation.
Do not assume a zero baseline supports a relative claim.

## Precision before data collection

On the preceding development sample BM25 plus this answerer delivered
9/200 unsupported proposals. At 500 questions and a halving of this rate,
the probability of a significant reduction depends on paired discordance.
[Exact calculation](../../nq_final/power.py) at 2.25% prevented and
zero introduced is 96.9%. At 3.25% prevented and 1% introduced it is 63.1%.
At 4.5% prevented and 2.25% introduced it is 42.4%. These are planning
assumptions. The fixed 500-question study is exploratory for rare failures.
Neither a null result nor an empty cell proves safety. No optional stopping.
