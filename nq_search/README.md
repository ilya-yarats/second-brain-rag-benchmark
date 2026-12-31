# Studies 6 and 7 · Local passage search

[Development design](../docs/plans/nq-v2-release.md) ·
[Transfer design](../docs/plans/nq-final.md) ·
[Saved scores](../results/nq_search/)

The development sample reuses study 4. The transfer sample uses separate
pages and questions. Both runs apply the same six retrieval methods to
every question, including nulls. Selecting a method or grading an answer
is outside this package. It reads neither answer keys nor generator output.

## Replay without models or network

From the repository root with Python 3.11 or later, run

```bash
python3 -B -m nq_search.replay dev
python3 -B -m nq_search.replay final
python3 -B -m unittest discover -s tests -p 'test_search_v2*.py' -v
```

Each split has three files in [results/nq_search](../results/nq_search/).

* `SPLIT.json` maps method → question key → five ordered paragraph IDs.
* `SPLIT-candidates.json` stores one question per line with ordered
  `[paragraph ID, score]` pairs for the first 100 BM25 and dense results,
  first 20 fused results and the cross-encoder scores for the union of
  the three reranking pools. Scores retain their original precision.
* `SPLIT-run.json` records SHA-256 hashes for inputs, assets, local NumPy
  files, candidates and rankings. It also records software versions,
  protocol, truncation counts and elapsed seconds.

Replay checks the question and index bindings and the candidate and ranking
hashes. It verifies ordering, membership and duplicate IDs, recomputes
fusion, limits each reranker to its own candidates and reconstructs all
top fives. Development BM25 must match all five positions of every
[study 4 result](../results/nq_quote/ranking.json). The replay takes
first-stage scores and logits as observations. Recomputing those scores
requires a full local rebuild.

## Full rebuild with public inputs and CPU inference

Use a clean checkout with the saved observations. Rebuild the
[study 4 corpus](../results/nq_quote/README.md) at `run/q4/corpus.json`
and the [transfer corpus](../nq_final/cohort.py) at `run/v2/corpus.json`
first. Install the three retrieval dependencies from
[requirements-macos.txt](../requirements-macos.txt) in a Python 3.11
environment. The first encode command can download the four missing model
assets from their pinned revisions. Omit `--fetch` for offline operation.

```bash
python3.11 -m pip install numpy==2.4.6 onnxruntime==1.32.0 tokenizers==0.22.2
python3.11 -B -m nq_search.encode dev run/q4/corpus.json --fetch
python3.11 -B -m nq_search.rank dev run/q4/corpus.json
python3.11 -B -m nq_search.encode final run/v2/corpus.json
python3.11 -B -m nq_search.rank final run/v2/corpus.json
```

The local cache lives under `run/v2/search/`. Encoding creates each
embedding file once. Reuse the cache for reranking. Use a fresh checkout
for another complete encode. Ranking checks saved IDs, order and scores
exactly. Floating-point arithmetic can vary by CPU, runtime and library
build, so a different environment can fail this strict check. For the
original observation runs only, `rank --write` created missing files
without overwriting prior records.

## Search definition

Paragraph identity is the first 20 hex digits of SHA-256 of the body.
The cohort builders merge identical bodies and use the first locator for
display. Each retriever sees the question and a paragraph's title, a
line feed and its body. Source positions and IDs are absent from model
inputs. Ranking uses descending scores with ascending paragraph ID for
ties, including cutoff ties.

1. BM25 uses [search.Index](../search.py) over all paragraphs with
   k1 = 1.2, b = 0.75 and repeated query terms retained.
2. [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)
   independently encodes questions and paragraphs up to 256 tokens
   including special tokens. Each vector averages non-padding token
   states and is L2 normalized. Exhaustive dot products give cosine scores.
3. Equal-weight reciprocal rank fusion adds `1 / (60 + rank)` for each
   appearance in either top 100. Ranks start at one. An absent candidate
   contributes zero for that list.
4. [MS MARCO TinyBERT](https://huggingface.co/cross-encoder/ms-marco-TinyBERT-L2-v2/tree/81d1926f67cb8eee2c2be17ca9f793c7c3bd20cc)
   reranks each top 20. Input pairs contain the question first and
   paragraph second. Truncation affects only the paragraph at 512 total
   tokens. A raw logit ranks the pair. A pair shared across methods is
   encoded once per question. Each method can return only its own top 20.

Both models use ONNX Runtime on CPU with six intra-op threads, one
inter-op thread and intra-op spinning disabled. Within each of the three
inference passes, start from sorted paragraph IDs, sorted question keys
or sorted key/paragraph pairs. Stable-sort by tokenized length after
truncation, then right-pad each batch of up to 16 to its longest member.
Restore input order before assigning scores.

Timing covers index construction, query encoding, lexical and dense
ranking, fusion and joint reranking separately. The encoding stages
include model load and tokenization. Lexical search includes score
reconstruction for the saved top 100. Joint reranking includes candidate
deduplication, model load, logits and sorting. Recorded times exclude
downloads, corpus preparation, file I/O outside those stages, replay,
evaluation and generation. Other local work can overlap these stages.
These are run costs on a shared machine. They cannot establish relative
online latency or the incremental time for one reranked method.
