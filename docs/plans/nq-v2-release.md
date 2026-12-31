# Release 2.0 · Real questions and evidence

Local release branch from b6825dd. No publication, no pushes, no personal
documents, remote inference or changes to the running application. Preserve
the seven study records, inputs and adverse results. Keep raw indexes, model
weights, caches and full source dumps outside the release. Integration into
main is separate. Leaving this branch unmerged rolls back the work.

## Study 6 · Development rule before retrieval

Use the 200 questions and 45,518-paragraph index from study 4, scored once
per question and method. Verify the archive fingerprint and reproduce the
original BM25 top five exactly. Compare BM25, all-MiniLM-L6-v2 dense cosine
and equal-weight reciprocal rank fusion (k=60, top 100 per list), each
with and without a frozen MS MARCO cross-encoder reranking the top 20.
Pin the exact assets, hashing, batching and lengths in the retrieval record.
All searches take the question alone. Deduplicate identical text by its
displayed locator. No answer string, source key, or grading signal enters
the retrievers. Report hit@1, hit@5 and truncated reciprocal rank on the
160 questions with accepted locations. The 40 nulls remain in the logs.
Count gained and lost hits, paired uncertainty, elapsed work and costs.
This stage tests search alone. The generation consequences are measured
in study 7. Select **one** alternative to BM25 by most top-five hits, then
most top-one hits, then fixed preference dense, hybrid, bm25_ce, dense_ce,
hybrid_ce. Always carry BM25. No per-question switching. Even a losing
alternative is retained to measure its transfer.

## Study 7 and delivery

Lock the full design, sampling, uncertainty, goals and comparisons before
examining any new scores or outputs. Evaluate ordinary RAG, each single
change and the combination on unused real questions. Use the best previous
reader and the paragraph check from 2.5. Keep inference and labels separate.
Verify all decisions and usable source ranges. Run regression gates and
independent reviews of the exact local version. Produce a self-contained
English research article, a browsable results view, versioned release notes,
reproduction commands and a clean local release archive. Negative findings
are a completed project outcome. Keep proposed future work separate.
