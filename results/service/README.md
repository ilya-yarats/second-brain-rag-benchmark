# What did the API actually return?

[Run the service](../../service/README.md) · [Question set](../../data/cases.json) · [Source notes](../../data/notes.json) · [Scoring code](../../service/evaluate.py)

I ran 72 HTTP requests against each configuration. The question set contains 60 answerable questions and 12 without evidence. Each row links to all returned answer texts, ranked note IDs, citations, individual timings and scores.

| Reader and context | All notes in top 5 | Answer match | Exact sources | Both | Correct refusals | HTTP p50 | HTTP p95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| [CPU, individual notes](extractive.json) | 57/60 | 28/60 | 38/60 | 26/60 | 11/12 | 70 ms | 79 ms |
| [CPU, loose pairs](loose.json) | 57/60 | 29/60 | 40/60 | 26/60 | 11/12 | 71 ms | 95 ms |
| [CPU, conservative pairs](paired.json) · default | 57/60 | 28/60 | 42/60 | **27/60** | 11/12 | 71 ms | 100 ms |
| [Qwen, answer first](generative.json) | 59/60 | 19/60 | 18/60 | 16/60 | 12/12 | 475 ms | 557 ms |
| [Qwen, sources first](source-first.json) | 59/60 | 2/60 | 4/60 | 2/60 | 12/12 | 492 ms | 713 ms |

The CPU reader uses BM25 and TinyRoBERTa. Qwen uses BM25, MiniLM and a link-aware ranking combined with reciprocal rank fusion. These are comparisons of complete pipelines. Changing the retriever and the model together prevents attributing differences to the model alone.

## One fix, one regression and a remaining failure

**b23 · Which policy applies?** The question asks how long temporary volumes remain available in the environment used for Mossrelay recovery drills. B17 names the Thistle enclave. B19 sets the grace period there. The single-note reader returned *90 minutes* from B19. A link and the phrase *thistle enclave* connected the passages, so the paired reader could cite both. Try **Two sources** in the [console](http://127.0.0.1:8000).

**c10 · One extra source can invalidate a correct answer.** The loose rule linked C08 and C10. Both were plausible matches, but C10 alone justified *directional horns*. The additional citation erased the gain on b23. I required each note to add at least two distinct query terms. This recovered c10 and retained b23. The stricter rule also produced a higher p95 in this run.

**b11 · Evidence can be complete while the answer is incomplete.** Both required sources were present. The paired reader copied *12* and omitted *workers*. The exact-answer check caught this. Only one of the 12 two-source questions passed both checks with the default reader. For c12, the reader returned *star* even though there was no supported answer. A literal match in a note cannot establish relevance.

![The two supporting notes open in the local console](console.png)

## Why the Qwen numbers differ from the original benchmark

The benchmark scores raw generations. The API checks each candidate **before** release. On the original prompt it served 22 answers and withheld 50. Ten had no answer, 28 lacked a citation and 12 lacked the answer span in the cited notes. Strict passes stayed at 16. The [earlier audit](../audit.md) retains the raw outputs for comparison.

I also tried asking for source numbers first. That variant served only four answers, so I kept the [original prompt](../../reader.py). To reproduce the rejected run, use the same generative setup and replace the system message with this text.

```text
Use only the numbered notes to answer the question. Prefer current rules.
Output the supporting note numbers FIRST in square brackets, then the shortest exact
answer copied from the notes. Include units. If two notes are needed, cite both.
Do not explain. If the notes do not establish the answer, write UNKNOWN.
Examples:
[2] cobalt blue
[3] [1] 12 metres
UNKNOWN
```

## Measurement limits

- One Apple M1 Pro, Python 3.11, one warmed Uvicorn worker per configuration, the public questions in file order and one request at a time. The local client opened a connection per request. Timings include loopback HTTP and reading the response. Startup, downloading weights and user interface rendering are excluded. The local runs had tracing enabled with no external exporter.
- Each p95 is the 69th of 72 sorted timings. Latency includes refusals. The console shows handler time for the latest 100 valid requests. Grafana uses five-minute histogram estimates. The three measurements answer different questions.
- Answer matching uses the original case and punctuation normalization. Exact sources require set equality. The default reader served 53 responses with answers and abstained 19 times. Abstentions on answerable questions count as misses.
- I inspected failures on this fixture while choosing the pairing rule. Treat these as development results. A separate held-out corpus and repeated concurrent load tests would be needed to estimate generalization and capacity.
