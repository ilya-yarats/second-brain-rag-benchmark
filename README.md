# Second Brain · Evidence search

## [Research release v2.0.0](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/tag/v2.0.0)

[**Can local RAG back up its answers?** (PDF)](ARTICLE-v2.pdf) ·
[Article text](ARTICLE-v2.md) · [Seven studies](RELEASE-v2.0.0.md) ·
[Download the offline viewer](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/download/v2.0.0/explorer.ru.html) ·
[Reproduce the result](results/nq_final/README.md)

On 500 real search questions from Natural Questions, the baseline returned
266 answers, 27 without adequate evidence. Reranked semantic search plus
a paragraph check returned 259 answers, nine without adequate evidence.
**46 more remained unresolved.** Exact, supported answers rose from 96 to
107, with a paired interval of -2 to +25 for the change. Search reached
82.5% of annotated passages in the top five, below the 85% target.

Open the [recorded comparison](results/nq_final/explorer.ru.html) locally
in a browser. Try the question about [the setting of a novel](results/nq_final/explorer.ru.html#2fcc8b2ce8cf324b).
The model gave the expected place and cited a paragraph about weddings.
The [report](results/nq_final/REPORT.md) explains how the evidence was scored.
The collection contains public Wikipedia snapshots. The application below
uses a separate index and has not adopted the study pipeline.

## Browser application

[**Ask a question and check the cited line**](https://second-brain-rag-lab.vercel.app/) · [Run it locally](evidence/README.md) · [Inspect the source selection](evidence/scripts/index.py)

A job posting asked about human approval and least privilege. I wanted to know what I could actually show in a code review.

The first search result points to [the schema for an iCloud write](https://github.com/ilya-yarats/apple-contacts-audit/blob/e42050ce4ac581ce38593efcb0cedca829916cba/.agents/skills/apple-contacts-audit/scripts/contacts_mcp.py#L69-L78). It requires a plan ID and explicit confirmation. [The validator](https://github.com/ilya-yarats/apple-contacts-audit/blob/e42050ce4ac581ce38593efcb0cedca829916cba/.agents/skills/apple-contacts-audit/scripts/contacts_mcp.py#L135-L149) checks the value. Neither passage tells you how broadly the account is authorized. That part still needs review.

## Try it

1. Click **Try a question about the code**. Qwen was asked what `contacts_cloud_apply` requires before a change. Click **[1]** to see [line 73](https://github.com/ilya-yarats/apple-contacts-audit/blob/e42050ce4ac581ce38593efcb0cedca829916cba/.agents/skills/apple-contacts-audit/scripts/contacts_mcp.py#L73). **Recorded** labels a previously generated public example.
2. For a fresh answer, enter a question ending in a question mark, search, then click **Generate locally**. Load Qwen2.5 0.5B from a local GGUF or download the weights (429 MB). **Live** means the model ran in your browser. With a phrase or job requirement, it summarizes the selected line.
3. Open the matching lines on GitHub. Turn on MiniLM to compare the order of the results.
4. Switch to **My files** to search your own notes, code, PDF or DOCX. The public index is replaced for that search. The tab reads the files locally.
5. With Markdown files loaded, choose **Test my notes**. It removes question lines and ranks the remaining notes for questions already present in your documents.

The public index contains 170 excerpts from 15 files in two open-source projects. Each excerpt has a repository, revision, file and line range. No user documents or search histories ship with the app.

## What does a citation prove?

The reader sees one source line chosen before generation. A click on **[1]** reveals that line in context. Try **Choose another line** to see how changing the evidence changes the answer. The application checks the quote, numbers, negative wording and word overlap. It withholds answers that fail those checks. A sentence can share the right words and still misinterpret them.

In the public example about CI, a Python setup step gave the model too little information about the rest of the stack. I kept the rejected result visible as a refusal. The [reader and controls](evidence/README.md#check-the-reader) include a second run that removes the originating note from the result list. The controls print aggregate counts only.

## What changed when I added a reranker?

On the approval question, plain BM25 missed the write schema. Expanding “approvals” to include “confirmation” helped bring it to first place. MiniLM then put a written approval policy above the implementation. I left reranking optional so readers can inspect the difference.

| Reference to find | BM25 rank | Expanded search | With MiniLM |
|---|---:|---:|---:|
| Cloud write confirmation | Missing | 1 | 2 |
| MCP initialization | 8 | 1 | 1 |
| GitHub Actions test job | 1 | 1 | 1 |
| Python execution in CI | 1 | 1 | 1 |

Two additional queries, for TypeScript and healthcare data, returned no passages in this selection. These six checks helped develop the system. They do not establish performance on unseen queries. A source match alone cannot establish a person's qualifications.

[Reproduce the comparison](evidence/README.md#compare-search-methods) · [Ranking code](evidence/web/search.mjs) · [Evaluation criteria](evidence/web/checks.mjs)

## Research beyond the release

[Study 3.2](results/nq_rerank/REPORT.md) compared seven ways to select five of the same twenty paragraphs. A learned score and simple rank fusion each found 140 of 156 references on new questions, up from 136. The primary comparison was inconclusive. [Compare all twenty positions](results/nq_rerank/explorer.ru.html) · [Reproduce offline](results/nq_rerank/README.md)

[Study 3.1](results/nq_inpage/REPORT.md) tested a second search inside articles already in view. The original and expanded searches each found 121 of 160 reference paragraphs. [Inspect the cases](results/nq_inpage/explorer.ru.html) · [Reproduce offline](results/nq_inpage/README.md) · [Research roadmap](docs/ROADMAP.md)

## Earlier research

The [original RAG study](ARCHIVE.md) explored citation errors and refusals using controlled synthetic data. Its [13 experiments](https://github.com/ilya-yarats/second-brain-rag-benchmark/releases/tag/v1.0.0), [FastAPI service](service/README.md) and [regression reports](results/selector-gate.md) remain available for reproduction at their existing paths. The current browser application uses a separate source index and evaluation. None of those historical cases are loaded or scored in it.

The [real-question pilot](results/nq_pilot/REPORT.md) checks whether the selected paragraph actually supports a proposed answer. It compares two ways to choose a citation across 20 Natural Questions articles. [Replay the pilot offline](results/nq_pilot/README.md).

The [200-question follow-up](results/nq_200/REPORT.md) runs retrieval and generation end to end. It records how often a usable citation reaches a separate verifier and what that check costs in lost answers. [Replay the comparison](results/nq_200/README.md).

The [generation study](results/nq_generation/REPORT.md) compares four readers on 200 new Natural Questions queries. It separates refusals, formatting failures and citations that do not support the answer. [All 14 conditions](results/nq_generation/TABLES.md) · [Offline replay](results/nq_generation/README.md).

The [verbatim quote study](results/nq_quote/REPORT.md) tests Qwen2.5 3B and 7B on 200 more real questions. It compares checking the full paragraph with requiring an exact quote and checking its meaning. [Detailed results](results/nq_quote/TABLES.md) · [Offline replay](results/nq_quote/README.md).

The [sentence selection study](results/nq_sentence/REPORT.md) keeps those same answers and source IDs fixed. It compares a selected sentence, its immediate neighbors and the full paragraph. [Detailed results](results/nq_sentence/TABLES.md) · [Offline replay](results/nq_sentence/README.md).
