# Series 2 · Experiment 5 · How much context does a citation need?

[Roadmap](../ROADMAP.md) · [Previous decision](../../results/nq_quote/REPORT.md#next-test)

## Scope locked before selection

Replay experiment 4 at `c0b6d0555b057eeddcf1d0fafb498a8082c1bb6b`.
This is a paired development comparison on the same 200 public Natural
Questions, with 160 reference answers. No new retrieval, generation,
notes, hosted inference or publication. Reuse both original JSON base
pipelines, including refusals and bad responses. Preserve question,
answer, source, source title, passage order and original IDs.

* Give the original generator the question, proposed answer, article
  title and numbered sentences of its cited paragraph. Request exactly
  one most relevant sentence number, even if no sentence suffices alone.
  This forced choice is a locator. It cannot accept the answer. No
  examples, reference, previous scores, retrieval rank, answer changes,
  loose parsing, default selection or retries. Reject an invalid ID.
* Slice original case-sensitive text using stored half-open Unicode
  offsets. Compare the selected sentence with that sentence plus one
  predecessor and one successor where present, bounded by the paragraph.
  The third arm uses the whole paragraph regardless of selection success.
  Keep all displayed text between the start and end intact.
* Hold the verifier fixed within each pipeline. Qwen2.5 7B checks 3B and
  3B checks 7B. Use the original title, rubric and S-only release decision.
  Reuse exact prior verifier prompts on the same model including the full
  comparator. Deduplicate identical inputs. Run new MLX requests with
  the same weights, greedy decoding, seed 0, microbatches of six and five
  output tokens. Score both intact and evidence-removed controls and
  carry through all empty controls.
* Reuse both independent readings on identical evidence. For each new
  distinct evidence card obtain two blind S/N/U assessments from only
  question, proposed answer, article and text. Exclude model, ID choice,
  arm, verifier result, reference and other assessments. A disagreement
  becomes U. Report new agreement and failures in the displayed text as
  well as support in the full source.

## Analysis and decision

Primary contrast is neighbors minus one sentence. Measure changes in
(1) exact, paragraph-supported answers on 160 questions and (2) unsupported
deliveries judged from the paragraph on all 200. Require both endpoints
to be reported, even if they conflict. Resample whole paired questions
within annotation strata 10,000 times with seed 0. Use Bonferroni 98.75%
intervals across two endpoints and two pipelines, descriptive 95% otherwise.
Call the window clearly better only for a positive lower benefit bound and
a nonpositive upper harm bound. Also show coverage, unresolved deliveries,
reference location, support from both views, new and lost successes,
identical-window counts, performance when evidence actually changes, and
random withholding at equal volume within each stratum.

Reapply the prior screening rule descriptively to each filter against the
unfiltered base. Look for fewer unsupported answers with the descriptive
interval below zero, at least 90% of exact supported answers by count and
zero empty deliveries. The final series targets are in the roadmap.
This study cannot improve retrieval or establish performance on new data.
Mid-study fixes to scoring and reporting must preserve locked observations.
Validate every stage and raw token sequence, run focused and regression
tests, replay from a clean archive and independently review the exact
local revision. Leave the branch unmerged to roll back.
