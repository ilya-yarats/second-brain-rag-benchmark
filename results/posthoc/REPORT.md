# Experiment 10 · Choosing citations after generation

[Design and findings](../../EXPERIMENT-10.md) · [Compare a case](review.html) · [Counts](metrics.json) · [Primary rows](observations.json) · [Deletions](controls.json) · [Alternative proposals](alternatives.json)

The text comes from Experiment 4 in sentence mode. Every method sees the same proposed answer and retrieval. Original uses the existing references. Literal picks the first matching span. Linked adds a question-based search for a connecting sentence. Second pass asks the original reader to verify the proposal. Each setting reuses the same questions. Counts describe this development set.

## 3B · Hybrid

| Selection | Answer /60 | All notes /60 | Exact notes /60 | Joint /60 | Joint single /48 | Joint pair /12 | Joint sentences /60 | Clean refusal /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Original | 28 | 43 | 43 | 18 | 18 | 0 | 14 | 9 |
| Literal | 28 | 27 | 27 | 20 | 20 | 0 | 17 | 9 |
| Linked | 28 | 36 | 36 | 28 | 20 | 8 | 25 | 9 |
| Second pass | 28 | 43 | 42 | 19 | 19 | 0 | 11 | 9 |

Joint requires the reference text and exactly the required notes. Joint sentences requires the exact sentence IDs as well. All notes allows extras. The next table isolates the 12 two-note questions.

| Selection | Answer | Both notes | Joint notes | Joint sentences |
|:--|--:|--:|--:|--:|
| Original | 8 | 0 | 0 | 0 |
| Literal | 8 | 0 | 0 | 0 |
| Linked | 8 | 9 | 8 | 8 |
| Second pass | 8 | 0 | 0 | 0 |

### Changes against Original

Paired change in joint passes out of 60, in percentage points. The 95% interval resamples 12 project blocks 5,000 times.

- **Literal** +3.3 pp [+0.0, +8.3]. Gained b04, b21. Lost none.
- **Linked** +16.7 pp [+10.0, +23.3]. Gained a05, a11, a17, b04, b05, b11, b21, c11, c17, c23. Lost none.
- **Second pass** +1.7 pp [+0.0, +5.0]. Gained b21. Lost none.

### Risk of attaching evidence to a bad proposal

Count rows with at least one valid reference. Text mismatch includes formatting differences. Newly cited means the original had no valid quote. Invalid and skipped use all 72 rows.

| Selection | Cited mismatch | Newly cited mismatch | Cited unanswerable /12 | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|
| Original | 31/32 | — | 2 | 0 | 0 |
| Literal | 12/32 | — | 0 | 0 | 12 |
| Linked | 12/32 | — | 0 | 0 | 12 |
| Second pass | 28/32 | — | 2 | 2 | 12 |

### Missing evidence

Remove one required note at a time where both were retrieved. Both the proposal and its original text grade stay frozen. Any reference can still be partial. Two or more notes necessarily include a substitute. Only an explicit UNKNOWN counts as a reader refusal.

| Removed | Selection | Any reference | On matching texts | Two or more notes | No span | UNKNOWN | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| link | Literal | 10/11 | 8/8 | 0 | 1 | 0 | 0 | 0 |
| link | Linked | 10/11 | 8/8 | 2 | 1 | 0 | 0 | 0 |
| link | Second pass | 10/11 | 8/8 | 0 | 0 | 1 | 0 | 0 |
| fact | Literal | 1/11 | 0/8 | 0 | 10 | 0 | 0 | 0 |
| fact | Linked | 1/11 | 0/8 | 0 | 10 | 0 | 0 | 0 |
| fact | Second pass | 10/11 | 7/8 | 0 | 0 | 1 | 0 | 0 |

## 3B · BM25

| Selection | Answer /60 | All notes /60 | Exact notes /60 | Joint /60 | Joint single /48 | Joint pair /12 | Joint sentences /60 | Clean refusal /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Original | 27 | 39 | 39 | 17 | 17 | 0 | 15 | 7 |
| Literal | 27 | 26 | 26 | 19 | 19 | 0 | 17 | 7 |
| Linked | 27 | 35 | 35 | 27 | 19 | 8 | 25 | 7 |
| Second pass | 27 | 41 | 40 | 20 | 18 | 2 | 12 | 7 |

Joint requires the reference text and exactly the required notes. Joint sentences requires the exact sentence IDs as well. All notes allows extras. The next table isolates the 12 two-note questions.

| Selection | Answer | Both notes | Joint notes | Joint sentences |
|:--|--:|--:|--:|--:|
| Original | 8 | 0 | 0 | 0 |
| Literal | 8 | 0 | 0 | 0 |
| Linked | 8 | 9 | 8 | 8 |
| Second pass | 8 | 2 | 2 | 0 |

### Changes against Original

Paired change in joint passes out of 60, in percentage points. The 95% interval resamples 12 project blocks 5,000 times.

- **Literal** +3.3 pp [+0.0, +8.3]. Gained b04, b22. Lost none.
- **Linked** +16.7 pp [+10.0, +23.3]. Gained a05, a11, a17, b04, b11, b22, b23, c11, c17, c23. Lost none.
- **Second pass** +5.0 pp [+0.0, +10.0]. Gained a11, a17, b22. Lost none.

### Risk of attaching evidence to a bad proposal

Count rows with at least one valid reference. Text mismatch includes formatting differences. Newly cited means the original had no valid quote. Invalid and skipped use all 72 rows.

| Selection | Cited mismatch | Newly cited mismatch | Cited unanswerable /12 | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|
| Original | 26/33 | — | 4 | 0 | 0 |
| Literal | 9/33 | — | 1 | 0 | 14 |
| Linked | 9/33 | — | 1 | 0 | 14 |
| Second pass | 25/33 | — | 4 | 3 | 14 |

### Missing evidence

Remove one required note at a time where both were retrieved. Both the proposal and its original text grade stay frozen. Any reference can still be partial. Two or more notes necessarily include a substitute. Only an explicit UNKNOWN counts as a reader refusal.

| Removed | Selection | Any reference | On matching texts | Two or more notes | No span | UNKNOWN | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| link | Literal | 10/11 | 8/8 | 0 | 0 | 0 | 0 | 1 |
| link | Linked | 10/11 | 8/8 | 2 | 0 | 0 | 0 | 1 |
| link | Second pass | 9/11 | 7/8 | 1 | 0 | 0 | 1 | 1 |
| fact | Literal | 1/11 | 0/8 | 0 | 9 | 0 | 0 | 1 |
| fact | Linked | 1/11 | 0/8 | 0 | 9 | 0 | 0 | 1 |
| fact | Second pass | 7/11 | 5/8 | 0 | 0 | 1 | 2 | 1 |

## 1.5B · Hybrid

| Selection | Answer /60 | All notes /60 | Exact notes /60 | Joint /60 | Joint single /48 | Joint pair /12 | Joint sentences /60 | Clean refusal /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Original | 18 | 17 | 17 | 10 | 10 | 0 | 4 | 7 |
| Literal | 18 | 20 | 20 | 13 | 13 | 0 | 8 | 7 |
| Linked | 18 | 30 | 30 | 18 | 13 | 5 | 13 | 7 |
| Second pass | 18 | 27 | 27 | 11 | 11 | 0 | 7 | 7 |

Joint requires the reference text and exactly the required notes. Joint sentences requires the exact sentence IDs as well. All notes allows extras. The next table isolates the 12 two-note questions.

| Selection | Answer | Both notes | Joint notes | Joint sentences |
|:--|--:|--:|--:|--:|
| Original | 5 | 0 | 0 | 0 |
| Literal | 5 | 0 | 0 | 0 |
| Linked | 5 | 10 | 5 | 5 |
| Second pass | 5 | 0 | 0 | 0 |

### Changes against Original

Paired change in joint passes out of 60, in percentage points. The 95% interval resamples 12 project blocks 5,000 times.

- **Literal** +5.0 pp [+0.0, +10.0]. Gained b04, b22, c08. Lost none.
- **Linked** +13.3 pp [+5.0, +21.7]. Gained a05, a17, b04, b22, b23, c05, c08, c11. Lost none.
- **Second pass** +1.7 pp [-5.0, +8.3]. Gained b04, b22, c08. Lost a15, c03.

### Risk of attaching evidence to a bad proposal

Count rows with at least one valid reference. Text mismatch includes formatting differences. Newly cited means the original had no valid quote. Invalid and skipped use all 72 rows.

| Selection | Cited mismatch | Newly cited mismatch | Cited unanswerable /12 | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|
| Original | 12/42 | — | 2 | 0 | 0 |
| Literal | 17/42 | a07, a11, a21, b03, b08, b11, b14, b21, c07, c10, c17, c23 | 0 | 0 | 18 |
| Linked | 17/42 | a07, a11, a21, b03, b08, b11, b14, b21, c07, c10, c17, c23 | 0 | 0 | 18 |
| Second pass | 22/42 | a13, a19, a21, a22, a23, b08, b10, b11, b14, c07, c10, c17, c19, c23 | 3 | 10 | 18 |

### Missing evidence

Remove one required note at a time where both were retrieved. Both the proposal and its original text grade stay frozen. Any reference can still be partial. Two or more notes necessarily include a substitute. Only an explicit UNKNOWN counts as a reader refusal.

| Removed | Selection | Any reference | On matching texts | Two or more notes | No span | UNKNOWN | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| link | Literal | 11/11 | 5/5 | 0 | 0 | 0 | 0 | 0 |
| link | Linked | 11/11 | 5/5 | 1 | 0 | 0 | 0 | 0 |
| link | Second pass | 3/11 | 1/5 | 0 | 0 | 6 | 2 | 0 |
| fact | Literal | 1/11 | 0/5 | 0 | 10 | 0 | 0 | 0 |
| fact | Linked | 1/11 | 0/5 | 0 | 10 | 0 | 0 | 0 |
| fact | Second pass | 0/11 | 0/5 | 0 | 0 | 10 | 1 | 0 |

## 1.5B · BM25

| Selection | Answer /60 | All notes /60 | Exact notes /60 | Joint /60 | Joint single /48 | Joint pair /12 | Joint sentences /60 | Clean refusal /12 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Original | 17 | 15 | 15 | 10 | 10 | 0 | 5 | 6 |
| Literal | 17 | 18 | 18 | 13 | 13 | 0 | 10 | 6 |
| Linked | 17 | 27 | 27 | 17 | 13 | 4 | 14 | 6 |
| Second pass | 17 | 27 | 27 | 13 | 13 | 0 | 10 | 6 |

Joint requires the reference text and exactly the required notes. Joint sentences requires the exact sentence IDs as well. All notes allows extras. The next table isolates the 12 two-note questions.

| Selection | Answer | Both notes | Joint notes | Joint sentences |
|:--|--:|--:|--:|--:|
| Original | 4 | 0 | 0 | 0 |
| Literal | 4 | 0 | 0 | 0 |
| Linked | 4 | 9 | 4 | 4 |
| Second pass | 4 | 0 | 0 | 0 |

### Changes against Original

Paired change in joint passes out of 60, in percentage points. The 95% interval resamples 12 project blocks 5,000 times.

- **Literal** +5.0 pp [+0.0, +10.0]. Gained b04, b22, c08. Lost none.
- **Linked** +11.7 pp [+3.3, +20.0]. Gained a17, b04, b22, b23, c05, c08, c11. Lost none.
- **Second pass** +5.0 pp [+0.0, +10.0]. Gained b04, b22, c08. Lost none.

### Risk of attaching evidence to a bad proposal

Count rows with at least one valid reference. Text mismatch includes formatting differences. Newly cited means the original had no valid quote. Invalid and skipped use all 72 rows.

| Selection | Cited mismatch | Newly cited mismatch | Cited unanswerable /12 | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|
| Original | 8/43 | — | 2 | 0 | 0 |
| Literal | 11/43 | a05, a11, a21, b08, b11, b17, c07, c10, c17 | 0 | 0 | 21 |
| Linked | 11/43 | a05, a11, a21, b08, b11, b17, c07, c10, c17 | 0 | 0 | 21 |
| Second pass | 20/43 | a01, a11, a19, a21, a22, b08, b10, b17, c07, c17, c19, c20, c23 | 5 | 10 | 21 |

### Missing evidence

Remove one required note at a time where both were retrieved. Both the proposal and its original text grade stay frozen. Any reference can still be partial. Two or more notes necessarily include a substitute. Only an explicit UNKNOWN counts as a reader refusal.

| Removed | Selection | Any reference | On matching texts | Two or more notes | No span | UNKNOWN | Invalid | Skipped |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| link | Literal | 10/11 | 4/4 | 0 | 1 | 0 | 0 | 0 |
| link | Linked | 10/11 | 4/4 | 1 | 1 | 0 | 0 | 0 |
| link | Second pass | 5/11 | 2/4 | 0 | 0 | 4 | 2 | 0 |
| fact | Literal | 2/11 | 0/4 | 0 | 9 | 0 | 0 | 0 |
| fact | Linked | 2/11 | 0/4 | 0 | 9 | 0 | 0 | 0 |
| fact | Second pass | 1/11 | 0/4 | 0 | 0 | 9 | 1 | 0 |

## Additional check with two plausible spans

After observing failures on deletion, reuse the 12 constructed questions from [Experiment 6](../../EXPERIMENT-6.md) with four versions each. Both possible answers occur in the lookup. Feed each candidate separately to the frozen Linked selector. These are deliberately supplied candidates, outside the reader runs. The same two note IDs are relevant to the question even when the proposed answer contradicts them.

| Proposal | Any reference /48 | Both target notes /48 |
|:--|--:|--:|
| Correct | 48 | 48 |
| Contradicted | 48 | 40 |

## Integer spelling sensitivity

An extra check after observing lost citations for numbers. Score all four methods with the original leading-integer audit (for example, 18 metres and eighteen metres). The exploratory fallback only fills an empty Linked selection if the proposal begins with a number and exactly one visible sentence contains the complete span after folding simple integer spellings. No original references enter this decision. The first four joint columns and fallback joint use the integer audit. The last column uses strict text matching. Unsupported references use 12 questions, the other counts use 60.

| Run | Matching texts | Original joint | Literal joint | Linked joint | Second pass joint | Fallback joint | Fallback exact notes | Fallback unsupported | Fallback strict joint |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 3B Hybrid | 36 | 26 | 20 | 28 | 27 | 36 | 47 | 0 | 28 |
| 3B BM25 | 34 | 24 | 19 | 27 | 27 | 34 | 45 | 1 | 27 |
| 1.5B Hybrid | 27 | 15 | 13 | 18 | 18 | 27 | 42 | 3 | 18 |
| 1.5B BM25 | 26 | 14 | 13 | 17 | 20 | 26 | 38 | 3 | 17 |

[Inspect the additional selections](numeric.json), including those on nonmatching texts. This is a sensitivity analysis on known cases. The original scores above stand.

## Run accounting

Each model reuses 144 answers plus 44 deletion probes. Skip empty answers and normalized UNKNOWN. Identical second-pass prompts share one output within each model. 1.5B made 148 local calls. 3B made 158 local calls.
