# Experiment 3 · Does citing each step improve attribution?

[Results and paired comparisons](results/citations/REPORT.md) · [Offline viewer](results/citations/review.html) · [Recorded scores](results/citations/metrics.json)

**Asking for a quote and source per step did not improve two-source attribution in this run.** The strongest limitation is format compliance. With 1.5B, zero step responses on two-source questions met the strict schema. With 3B, only four did per search method. The two 3B step responses that matched the answer and source set both quoted note headers instead of evidence from the body.

| Search | Model | List parsed | Steps parsed | List joint | Steps joint | Steps joint with verified body quotes |
|:--|:--|--:|--:|--:|--:|--:|
| BM25 | 1.5B | 2 | 0 | 0 | 0 | 0 |
| Hybrid | 1.5B | 1 | 0 | 0 | 0 | 0 |
| BM25 | 3B | 12 | 4 | 5 | 1 | 0 |
| Hybrid | 3B | 10 | 4 | 4 | 1 | 0 |

Each count uses the same 12 two-source questions per search method. Both notes were in the input on 11. With 3B, switching to steps cost four passes and gained one on Hybrid, a change of −25 percentage points (95% project bootstrap interval −58.3 to +8.3). BM25 lost four and gained none (−33.3 points, interval −58.3 to −8.3). These figures include serialization failures. Among questions where both schemas parsed, Hybrid had just three comparable cases and BM25 had four. The underlying ability to reason across notes remains uncertain.

**Answerable cases and refusals point in different directions.** For Hybrid 3B, the list and steps had 23 and 10 joint passes out of 60, with 1 and 6 correct abstentions out of 12. The direct prompt had 10 and 9 respectively. On Hybrid 1.5B, allowing wrappers raised list and step passes to 23 and 24 out of 60. The two-source subset had 1 and 0 passes respectively. Both formats missed all 12 abstentions. Six step responses returned UNKNOWN together with a citation.

**A simple rule can move the aggregate score.** On the archived 1.5B Hybrid answers, assigning the first note whenever a substantive answer lacked a source raised joint passes from 16 to 20. Matching the answer span in a note body raised the count to 21. Neither rule credited any two-source question. The text never changed. A higher aggregate citation score can reflect the rank of a single answer-bearing note.

## Protocol

The source snapshot is `5344577`. The original answers, retrieval rankings and sentence key stay frozen. This is an exploratory comparison on an already inspected development set. Keep the primary counts even if a format performs poorly. The public fixture is synthetic.

1. Replay three citation rules against the saved 1.5B outputs. Keep answer text fixed. Replace citations with rank one, fill missing citations with rank one, or fill missing citations with the first note containing the normalized answer. Leave empty text and UNKNOWN alone. The rules have no access to labels.
2. Run the same 72 questions with both saved search methods on Qwen2.5 Instruct 1.5B and 3B in 4-bit MLX. Compare the direct prompt (32 tokens, original contract), a JSON source list and JSON evidence steps (160 tokens each). The JSON comparison tests the added obligation to quote evidence and bind a source to each step. No repair calls or response retries. Neither prompt receives the question type, reference answer or required source count.
3. Separately show only the labeled sentences of all eligible two-note questions, keeping the original rank labels. This diagnostic uses the answer key and is excluded from the primary score. Include the original four partial hybrid citations in the analysis.
4. Primary comparison is exact answer and exact note set, steps versus list, on the 12 two-source questions per method and model. Also report all 60 answerable cases, 48 single-source cases, 12 abstentions, format failures, invalid IDs, evidence alignment, and paired gains and losses. Report the two retrieval conditions separately. They share questions.
5. Keep malformed output in the denominator. Verify source IDs against the visible context. Check each quote against its assigned note and separately against the labeled supporting sentences. These are span checks, with no semantic entailment claim. Preserve both raw responses and labels for inspection.

## Verification and scope

Regenerate scores locally from the recorded outputs. Check method, model, asset pins, prompt hashes, context order and row completeness, including diagnostic exclusions. Recheck historical log hashes, offline reports and viewers. Manual review covers missing citations, extra sources, wrong ranks and empty evidence. Local branch only. Reverting the reporting and experiment commits restores the previous views. All weights stay outside the public artifacts.

## Additional checks decided after seeing outputs

After observing formatting failures in 1.5B and a partial 3B run, add one short controlled prompt to isolate role assignment from JSON serialization. Keep the original direct user input, examples, output format, 32-token cap and decoding. Replace one sentence in the direct system prompt to ask for the link first and the final fact second. Use all 72 questions and both methods per model, plus the same 11 eligible diagnostic questions per method. Compare with the direct arm already generated. No parameter sweep. Score the ordered pair against manually checked link and fact roles on the 12 two-source questions. Check text, exact sets and abstentions separately, including on single-source questions. Report this comparison separately from the primary JSON test.

The second parser accepts one complete Markdown code fence, a singleton array around one object, or both. It uses the same raw responses. It never searches a paragraph for a useful JSON fragment or coerces a string to an integer. The primary parser accepts only the bare object. All format errors remain in the denominator. Scores for this sensitivity check and the link-first control are exploratory.

## Link-first control without JSON

Changing one sentence in the original direct prompt had mixed results. With 3B, joint passes on two-source questions went from 1 to 2 for Hybrid and from 5 to 3 for BM25. Only one Hybrid answer and zero BM25 answers passed with the ranks in the requested role order. 1.5B remained at zero on both methods. On the 60 answerable cases 3B rose from 10 to 15 joint passes on Hybrid and from 13 to 19 on BM25, while correct refusals fell from 9 to 8 and from 10 to 7 respectively.

In b17, BM25 3B returned the direct prompt example `12 metres [3] [1]` verbatim for a question about a journal. The phrase did not occur in the five input notes. After the run, a string check found an unsupported match to either example answer on four of 72 link-first responses per search method for 3B. The direct baseline had two per method. Varying demonstration content independently would help test whether the example caused these errors.

## With both reference passages supplied

The main comparison shows the original five notes. A second pass supplies only the two reference sentences with their original ranks and titles. This uses labels and can expose a format problem even when search has been removed from the task.

On Hybrid 3B with those passages, JSON steps passes the answer and ID check on b17 and c05. Both responses include both full sentences under the correct ranks. In b17 each claim also includes a note heading. In c05 there is a third, unsupported heading-like claim. The all-quotes test rejects both. An additional post-hoc coverage check (`coverage_pass`) records that every required sentence appeared under the right ID, even if other material was present. It does not certify the extra text. The stricter `copied_pass` also requires every claim to match a body span.

On the original four partial Hybrid citations (a05, a17, c05 and c11), direct 1.5B again returned four correct answers with only one source apiece. Reinterpreting the wrapped responses yielded two exact joint passes from the list and zero from the steps. This is a selected subset of the diagnostic, separate from the primary 12-question result.

## Three cases to inspect

Open the [offline comparison](results/citations/review.html), choose the indicated search method and compare one question at a time.

- **b17, Hybrid, 3B, JSON steps.** The answer is *watch journal*. B12 routes unanswered pages to the harbor rotation. B14 says where the rotation logs them. The response returns both IDs and title-like labels instead of quotes from the bodies. It passes answer plus exact set and fails quote verification.
- **c11, BM25, 3B, JSON steps.** The correct answer is *cork wedges*. C06 identifies the cabinet and C07 describes its upper compartment. Both ranks are correct. Both claims reproduce headers. The bodies are what the prompt required.
- **b23, Hybrid.** The original 1.5B reader cites B15 for *90 minutes*, but B15 specifies seven. In the unwrapped 1.5B JSON steps run, the model copies the 90-minute sentence correctly from B19. It still omits B17, which links Mossrelay drills to the thistle enclave. The 3B direct answer has both ranks. Its steps response lacks a closing brace and assigns B19's 90-minute sentence to rank 1 (B17). This last observation is a manual inspection. The strict parser gives the malformed object no credit.

## Scoring details

- The two JSON prompts share the same instruction prefix, user text, greedy decoding and token budget. The list uses `{"answer":"…","sources":[2]}`. Steps uses `{"answer":"…","steps":[{"claim":"…","source":2}]}`. These examples show the schema. The actual instructions are in [citation_run.py](citation_run.py). The local Python validator uses only the standard library. Generation has no grammar constraints, fallback, automatic repair or external judge.
- An element of `steps` is an evidence quote paired with a one-based rank. Both JSON arms require exact field names, no extra or duplicate fields, a nonempty answer without a bracketed index and integer ranks. Invalid or unshown ranks fail the exact set check. A well-formed response with a wrong ID still earns its text score. Malformed JSON or schema errors produce no parsed answer, even when a human can read it. Strict JSON results measure end-to-end contract compliance.
- Normalize text and deduplicate cited notes as in the original reader. A reference cited alongside a distractor contributes to completeness and fails the exact set check. Repeated steps are checked individually for attribution. Abstention requires UNKNOWN and zero sources. The role-order check separately requires exactly two rank occurrences in the expected order. [The role pairs](citation_score.py) were assigned by reading each pair of reference passages and stay outside generation.
- A quote must be a contiguous span in the assigned visible body. Preserve case, punctuation and word boundaries, folding whitespace. Two further diagnostics distinguish quotes falling within one reference sentence from copying every required sentence in full. For example, a short quote can match one of two sentences in b01. A quote spanning both in c03 can fail the single-sentence check despite copying all the evidence. Neither diagnostic establishes meaning or rules out a misleading quote.
- For the original responses, search the cited bodies for the whole token sequence of an answer containing a simple integer. Allow the same limited dictionary of English numerals used in the [spelling check](results/REPORT.md#integer-spelling-sensitivity). Check all 72 questions, including unanswerable ones. Keep this lexical check separate from citation scores. There is no labeled benchmark for dates or named entities here.
- A paired change is the second score minus the first on the same question. [metrics.json](results/citations/metrics.json) gives gained and lost IDs and 95% percentile intervals from 5,000 paired project resamples with seed 71. Never pool the two methods or count repeated parsers as independent samples. The corpus has only 12 projects and one bridge per project. The 11-question diagnostic conditions on successful retrieval. A zero change on this fixture does not establish equivalence.

## Reproduce

Inspect the [report](results/citations/REPORT.md) and open the downloaded [viewer](results/citations/review.html) from disk. The viewer compares full contexts only. Toggle the JSON wrapper rule to inspect why a raw response failed. The diagnostic uses privileged passages and appears only in the separate tables and traces.

The recorded runs can be verified with Python 3.11+ and the standard library, without model files or a network connection.

```bash
python3 -m unittest -q
python3 audit.py --check
python3 passage_score.py --check
python3 passage_view.py --check
python3 citation_score.py --check
```

For a fresh local run on Apple silicon, use the environment from the [setup instructions](README.md#run-retrieval-and-generation-from-scratch). Only the first command below downloads model assets. The 1.5B and 3B 4-bit Qwen2.5 Instruct checkpoints are pinned by revision, size and SHA-256 in [models.py](models.py). The larger reader is opt-in. Both readers together need about 2.6 GB of weights. No vector index is needed for this experiment.

```bash
python models.py --models models --readers-only
python models.py --models models --readers-only --check-only
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
OUT=$(mktemp -d)
for size in 1.5B 3B; do
  python citation_run.py --models models --size "$size" --out "$OUT"
  python citation_run.py --models models --size "$size" --ordered --out "$OUT"
done
python citation_score.py --folder "$OUT"
python citation_score.py --folder "$OUT" --check
```

The fresh direct 1.5B run reproduced all 144 archived outputs verbatim. Each checkpoint produces 498 main responses and 166 additional responses. For each of four prompts, 144 use the original contexts and 22 use the labeled diagnostic. The two models therefore generate 1,328 responses. Rescoring archived answers, controls and alternative parsers involves no model calls. Run files include prompt hashes, ranks, model settings and raw text. Batches contain at most 16 prompts. A fresh run can differ across devices and library versions, even with greedy decoding. The local runner refuses to overwrite prior or partial traces.
