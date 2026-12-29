# Experiment 13 · Can we return more answers with the right evidence and fewer mistakes?

[Interactive case explorer](results/capstone/review.html) · [Scorecard](results/capstone/REPORT.md) · [Dataset](data/capstone.json) · [All decisions](results/capstone/observations.json)

**Close the series with the baseline unchanged.** On this new corpus, preparing the evidence and rebuilding citations yielded the most correct text-and-source pairs among the five primary policies. Treat the output as a draft. Automatic release with the final check was too restrictive. The combined system met three of four requirements. It retained only 31 exact answers against Base's 52. The predeclared minimum was 47.

| System | Correct text /140 | Text and exact notes /140 | Two-note joint /50 | Correct abstentions /60 | Strictly wrong releases /200 |
|:--|--:|--:|--:|--:|--:|
| Ordinary RAG | 52 | 10 | 3 | 3 | 145 |
| Same text, reassigned citations | 52 | 44 | 11 | 3 | 145 |
| Original draft with checks | 15 | 15 | 7 | 60 | 0 |
| Prepared evidence and reassigned citations | 81 | 71 | 18 | 11 | 101 |
| Combined including the final check | 31 | 31 | 10 | 60 | 1 |

### What transferred

BM25 retrieved the full reference set for 137 of the 140 answerable questions. Three misses ([q016](results/capstone/review.html#case=q016), [q167](results/capstone/review.html#case=q167), [q184](results/capstone/review.html#case=q184)) lacked the second document containing the lookup. The date filter correctly selected a unique applicable record in all 40 dated cases. This did not guarantee an exact response. Combined passed 21 of those 40.

Reassigning references to the exact same draft improved the joint count by 34 with no change in answer correctness or wrong releases. Preparing sources before generation also changed the generation prompt and candidate list. Its results cannot establish how much each change contributed alone.

### The cost of withholding

The final check released only 32 of 200 drafts. It rejected every proposal on the 50 single-source questions and correctly withheld answers on all 60 missing and conflicting questions. These groups all contain competing numbers in the same units. A correct refusal here does not establish that the system understood the conflict.

A diagnostic supplied the exact short answer for all 140 answerable cases. Just **57/140** survived with the correct sources, including **0/50** single, **17/50** linked and **40/40** dated questions. In 79 cases the competing-number check alone blocked the correct text. Three missed the span and one had an unresolved link. Even a perfect generator cannot fix that policy on these inputs.

### Evidence behind the decision

- On [q085](results/capstone/review.html#case=q085), the request is about a halo survey. The telescope uses the Cirrus preset. The lookup gives Nimbus 25 seconds and Cirrus 46. Base answered 25. The prepared reader gave 46, but the selector linked the lookup to a note about the dome. Checking the link recovered the actual Cirrus assignment and the right pair.
- On [q141](results/capstone/review.html#case=q141), the children's tour takes 35 minutes and the adult tour 60. Base and Prepared correctly returned 35 minutes with the right note. Combined withheld it because it saw a second duration. This is the main limitation of comparing numbers before establishing that the same conditions apply.
- The only strict Combined text failure was [q065](results/capstone/review.html#case=q065). The answer was *22 seconds per image* for *22 seconds*, with the correct source. Of the 145 Base text failures, 50 supplied the right numeral without the required unit. Counting just those bare numerals as acceptable would give 13 joint passes for Base, 84 for Linked, 100 for Prepared and 31 for Combined. The decision still holds. A number present somewhere in a long reply is a weaker test. [q125](results/capstone/review.html#case=q125) gave both 81 and 55 minutes.
- The new citation selector can attach convincing references to incorrect replies. The number of strict Base failures with at least one retrieved reference rose from 56 to 143 when references alone were replaced. This includes unit omissions. A link is a starting point for checking a claim.
- The author intended *survey line* and *measuring rope* in [q142](results/capstone/review.html#case=q142) to refer to the same item. This is potentially ambiguous. Dropping this conflict leaves 59/59 clean Combined refusals and 3/59 for Base. No answerable key changes.

### The separate threshold test

Applying the frozen Experiment 12 cutoff to 176 distinct masked prompts restored 18 additional exact text-and-source pairs. It also allowed two unsupported values ([q055](results/capstone/review.html#case=q055), [q151](results/capstone/review.html#case=q151)) and one unresolved contradiction ([q198](results/capstone/review.html#case=q198)). Of the remaining two strict mismatches, both included the right quantity with extra words. The resulting policy returned 54 answers, passed 49/140 jointly, including 12/50 with two notes, and withheld 57/60 unsupported or conflicting answers. Only 25 of the original 52 exact texts were retained on the same questions. Its aggregate of 49 exact texts includes newly recovered cases. This is a separate sensitivity analysis and cannot replace the comparison fixed in advance.

### End of the first series

Keep the prepared references for human review. Do not use these checks to automatically release answers. The evidence for a useful draft tool comes from a paired gain of 65 joint passes and four losses compared with Base, a net gain of 61 out of 140. The 95% theme bootstrap interval for the gain is 32.86 to 55.00 percentage points. For the strict Combined policy the gain is 21 out of 140 with an interval of 8.57 to 22.14 points. Combined retained just 13 of the 52 original exact texts and recovered 18 others.

One conclusion spans this series. Retrieval, answer correctness, citation completeness and whether to release the answer need separate scores. The record of experiments and the replay package are complete for this corpus. No change to the default reader, live service or external repository follows from the experiment.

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

## Audit trail and operating limits

- [Protocol](EXPERIMENT-13.md#decision-protocol-before-opening-the-new-questions) frozen at `5800e12`. [Policy](capstone.py), [runner](capstone_run.py), per-question scores and acceptance rule frozen at `fdb556a`. The [combined data](data/capstone.json) and [digest](data/capstone.sha256) followed at `10608b7`. No question was changed after assembly.
- Field and studio packs were authored separately. Each has 100 sites across ten themes. Questions use shared patterns within themes. All 200 queries, 450 titles and 450 bodies are distinct. No query or body duplicates a normalized string in the earlier fixture files. Unlike the older benchmark, a shared proper name helps retrieve most sites. Documents are short synthetic English prose, not real archives.
- Within the top five, the scope filter matches adjacent non-stopword title words shared with the question, preferring capitalized names and phrases repeated in titles. An explicit ISO date requires the Experiment 9 parser to resolve all matching periods and find one active record. The prompts include examples as in Experiment 4. An unambiguous distinguishing word in a separate assignment can select a row from a two-sentence table with the same unit. The second prompt keeps the same rank order among surviving notes. Other than this row selection the bodies stay intact.
- The Experiment 10 selector proposes sentence citations. To release, the checker requires a single eligible anchor in the proposed sources for a positive integer and one to four words. It keeps that document and adds the assignment when the matching row is identified. Otherwise it filters unsupported proposals and different quantities sharing the first unit word. This screen is intentionally broad. It cannot resolve synonyms, distinguish every condition or establish causality. A source reported by the system may differ from a citation suggested by the reader.
- The rehearsal with an ideal draft is a separate post-design diagnostic. It gives the checker the reference short text but does not give it the gold documents. The generated run never uses those answers. Another diagnostic distinguishes unit omissions and longer text containing the answer from other strict mismatches. Neither changes the acceptance decision.
- The two masked-response conditions in Experiment 12 had explicit assignments. Here the question doubles as the assignment if there is no bridge. The cutoff is from a different task. The probe gets only statements on which the conservative rule vetoed an actual draft. This measures the effect of an extra check on that subset, not an independent classifier on all records.

## Reproduce

From the repository root, run the following offline with Python 3.11 or later. The standard library is sufficient for checking saved decisions. This regenerates search ranks, prompts, choices, paired changes, the report and the viewer in memory.

```sh
python3 -B capstone_score.py --check
python3 -B -m unittest -q tests.test_capstone tests.test_capstone_view
```

To repeat generation use Apple silicon, the [pinned MLX environment](requirements-macos.txt) and the previously cached reader3 directory under models. The runner checks the local weights, requires a fresh log location and does not download. No embedding weights are needed. Use a temporary output directory for a repeat.

```sh
set -e
OUT=$(mktemp -d)
python capstone_run.py --models models --out "$OUT"
python capstone_score.py --folder "$OUT"
python capstone_score.py --folder "$OUT" --check
cmp "$OUT/observations.json" results/capstone/observations.json
```

Execution times vary. The final comparison ignores wall-clock metadata. Different MLX versions, quantization or batch sizes may change generated tokens or logits. Preserve the original [raw log](results/capstone/raw.json) when comparing results. The standalone [case viewer](results/capstone/review.html) contains the documents and displayed decisions and does not contact any service.
