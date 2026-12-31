# Series 2 · Evidence check on real questions

## Decision before scoring

Can a verifier judge a proposed short answer from the cited paragraph, independently
of generation? Does that judgment agree with finding the annotated location?
In v1.0.0, capstone case q013 can resolve both d005 and d144 with a proposed
answer of 13 even though the question has no supported answer. The existing
scorer compares the answer and ID set to a key. Leave it and the 13 runs intact.
The separate Python bytecode and SQLite FAQ audits already cover runtime checks
and neighboring FAQ entries. Here we test alternative evidence and ambiguity in
independently annotated real search traffic.

## Fixed scope

* Take the first 20 eligible distinct articles by quota from Natural Questions
  validation shard 0. Use slot 0 of five annotations as a fixed single-span
  proposal from a paragraph. No generation, rewriting or corruption. Restrict
  to short English passages and questions where the answer is absent from the
  question. Use the article title and paragraph only for interpretation.
* Build three paragraphs per question. Include the original, one immediately
  adjacent H2 section (lead counts), and a third from the article. Prefer
  hard alternatives repeating the exact answer tokens, then proximity.
  Take 10 with a second mention, five without one where at most two remaining
  annotators choose the original, five without one where at least three do.
  Limit these strata to the sampled panel. Data selection may use the key.
  This deliberately favorable, enriched panel measures verification and reranking.
* Before scoring, record a single provisional reading for every shuffled
  question/answer/paragraph without roles, scores or votes. S means the
  specific relation, entity, time and scope are supported. N means missing
  evidence or incompatible relation. U means plausible but unresolved scope,
  interpretation or partial support. Judge the frozen text, including the title.
  A missing annotation never establishes N. Preserve reasons and separate U.
* Evaluate location three ways. Resolve the paragraph against the pinned
  snapshot. Measure exact agreement with slot 0. Separately count agreement
  with any paragraph selected by at least two of the other four annotators.
  Exclude questions with no such reference from that last denominator and
  disclose reference availability in the panel. Count all four, including nulls.
* Use v1 BM25 by question and a second policy prioritizing literal answer
  mentions then BM25. Report support, location and their overlap per selected
  link. On all pairs compare a literal match detector with a frozen 3B reader
  judging one passage at a time. Record raw outputs and the full confusion
  matrix. Remove all evidence for one control per question. Do not tune the
  prompt on these cases. Treat invalid outputs as review, never approval.
* Keep the evidence key, reference votes and all identifiers out of verifier
  prompts. Lock input hashes, check normalized question/title uniqueness,
  question echoes, order stability, and the missing-context control. Public
  pretraining exposure remains possible. Cluster by question, report counts
  without independence claims or extrapolation to deployment.

## Completion and rollback

Rebuild inputs from the verified open shard, replay primary observations offline,
check invariants and edge cases, inspect disagreements, and request read-only
review of the exact local commit. Keep data attribution and adaptation terms
with results. No live product changes, publication or migration. The isolated
branch can be omitted in full. Keep frozen runs for comparison.
