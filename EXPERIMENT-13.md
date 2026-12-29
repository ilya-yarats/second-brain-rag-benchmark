# Experiment 13 · Can we return more answers with the right evidence and fewer mistakes?

## Decision protocol before opening the new questions

Start from local 3a7ecb9. Close the first series with a fixed comparison of complete pipelines. Freeze this protocol and the system code before reading the two new packs. Publish nothing. No real notes, external services, paid calls, tuning on the new data or changes to the default reader. Revert the additive experiment commits to remove the study. Main risks are exploiting regular templates and hiding errors with refusals. Hold the question set fixed for all comparisons and count lost correct answers explicitly.

Two independent synthetic packs each have ten themes of ten sites. Across them there are 50 questions supported by one note, 50 requiring two notes, 40 requiring a date decision, 30 missing the fact and 30 with conflicting sources of equal authority. Each site supplies one query and two or three records. Index all 450 together, with opaque shuffled IDs. The design specifies English, an explicit name in titles and question, literal numerical quantities with units, a date in ISO format for a time-specific request, and one answer at most. These are substantial constraints. Check the fixture for quality and duplicate questions before inference. Log any corrections. Reserve labels and site memberships for scoring only.

### Systems

Use the existing BM25 index, the same top five in the same order, and the cached Qwen2.5 3B Instruct 4-bit reader throughout. No dense model, web search, answer-key hints or extra retrieval. Greedy, seed 0, up to 32 output tokens. Give each generator the same question. Alternate generation order across questions and record batch costs. No retries.

1. **Base** is the original note-level RAG prompt and parser, including examples.
2. **Linked** keeps that answer text and replaces its references with the unmodified Experiment 10 selector, including cases where it returns nothing. Refusals keep the original output.
3. **Checked** applies the final evidence checks to the original draft. This isolates the effect of checking without a new generation.
4. **Prepared** restricts retrieved evidence by title matches to the question, uses the Experiment 9 prose date filter for explicit dates and a unique matching link to disambiguate a multi-row lookup when available. Keep the assignment and the selected rule. Ask for sentence references as in Experiment 4, then run the Experiment 10 selector. Refuse before generation if the scope or dated rule cannot be resolved.
5. **Combined** applies the same checks as Checked to the prepared draft. Require a numerical answer with a unit in a visible eligible sentence. Keep its actual source and any assignment connecting it to the query. Compare distinct rule conditions before using a lookup value. Withhold unresolved alternative values for the same unit. A withheld answer is uncited UNKNOWN. This is a conservative screen for possible conflicts, not a claim that every detected pair contradicts. A source reference reconstructed by code does not show which facts the reader used.

The main system uses the lessons of Experiments 2–12 selectively. Avoid destructive general sentence extraction (2), keep sentence IDs instead of requesting steps (3–4), retain the example format and require an attested span (5), preserve the bridge and compare both lookup rows before generation (6–7), check dates (8–9), rebuild references (10) and screen competing evidence (11–12). Do not treat word overlap as a semantic guarantee.

**Separate sensitivity check.** On same-unit disputes blocked by Combined, try relaxing the veto only if the 3B reader approves the chosen statement and rejects all competitors with numbers masked. Use the question as the only assignment when none is present. Apply the Experiment 12 Y minus N threshold fixed at -15.7578125 from all 64 original first/plain probes, without synonyms. The probe is outside the primary comparison. Keep its added calls and any unsafe releases separate.

### Success and stopping rule

Primary comparison is Combined vs Base. Count correct normalized text with the **exact** note set on all 140 answerable questions. Also require clean refusals (UNKNOWN and no citations) on the other 60. An unsafe release is a concrete response with incorrect normalized text or any concrete response on a missing or conflicting case. Mis-citations on correct answers are counted separately. Empty text and cited refusals fail their task. Report coverage, exact text, source-only accuracy, two-source success, losses, paired changes and performance by type. One question is one vote. Resample whole themes in pairs for uncertainty, since examples share templates.

Call this a **candidate for the next local evaluation** only if Combined improves joint successes and reduces unsafe releases vs Base, retains at least 90% as many exact answers, and does not lower two-note joint success. Otherwise keep the baseline as reference and state the trade-off. A 95% interval crossing zero warrants caution. No production or real-archive claim either way. Close this series after scoring, validation, and packaging without optimizing on the 200 cases. Measure computation using elapsed batch time divided by questions, separately from search and processing. These are offline throughput costs, not interactive latency.

Reproduction must work offline from saved logs without model files. Check the input digest, recomputed search and prompt fingerprints, supported-source boundaries, separate label-free decisions, aggregate totals, viewer, and existing project tests.
