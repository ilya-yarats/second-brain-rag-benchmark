# RAG reader gate · BLOCK

Direct replay vs. sentence selection plus generation (Experiment 2).

Fixed top five · 60 answerable questions and 12 abstentions per method. A lost check on any question or a reader p95 increase above 10% blocks release.

| Context | Check | Baseline | Candidate | Lost | Gained |
|:--|:--|--:|--:|--:|--:|
| bm25 | Answer | 26/60 | 9/60 | 18 | 1 |
| bm25 | All cited | 22/60 | 18/60 | 9 | 5 |
| bm25 | Exact sources | 22/60 | 17/60 | 10 | 5 |
| bm25 | Both | 14/60 | 8/60 | 8 | 2 |
| bm25 | Abstention | 7/12 | 8/12 | 2 | 3 |
| graph_fusion | Answer | 26/60 | 10/60 | 19 | 3 |
| graph_fusion | All cited | 22/60 | 23/60 | 7 | 8 |
| graph_fusion | Exact sources | 22/60 | 22/60 | 8 | 8 |
| graph_fusion | Both | 16/60 | 7/60 | 13 | 4 |
| graph_fusion | Abstention | 8/12 | 7/12 | 4 | 3 |

The historical citation checks resolve IDs against the original five notes. After selection, only some notes contributed a sentence to the final prompt. Requiring every cited ID to have a visible sentence leaves these exact source sets:

- bm25: 12/60
- graph_fusion: 14/60

## Reader latency from recorded samples

| Context | Baseline p95 | Candidate p95 | Limit | Decision |
|:--|--:|--:|--:|:--|
| bm25 | 542.414 ms | 863.490 ms | 596.6554 ms | BLOCK |
| graph_fusion | 563.836 ms | 923.163 ms | 620.2196 ms | BLOCK |

## Regressions by question

| Context | ID | Lost checks | Required | Cited |
|:--|:--|:--|:--|:--|
| bm25 | a04 | All cited, Exact sources | A05 | — |
| bm25 | a05 | Answer | A01, A02 | — |
| bm25 | a07 | Answer, All cited, Exact sources, Both | A06 | — |
| bm25 | a14 | Answer, All cited, Exact sources, Both | A13 | — |
| bm25 | a16 | Answer, All cited, Exact sources, Both | A15 | — |
| bm25 | a17 | Answer | A11, A12 | A11 |
| bm25 | b02 | All cited, Exact sources | B02 | — |
| bm25 | b09 | All cited, Exact sources | B06 | — |
| bm25 | b12 | Abstention | — | B06 |
| bm25 | b14 | Answer, All cited, Exact sources, Both | B12 | — |
| bm25 | b15 | Answer, Both | B11 | B11 |
| bm25 | b16 | Answer, All cited, Exact sources, Both | B13 | — |
| bm25 | b19 | Answer, Exact sources, Both | B16 | A09, B16 |
| bm25 | b22 | Answer | B18 | B18 |
| bm25 | b23 | Answer | B17, B19 | — |
| bm25 | b24 | Abstention | — | B16 |
| bm25 | c02 | Answer | C01 | — |
| bm25 | c05 | Answer | C01, C02 | — |
| bm25 | c08 | Answer | C06 | — |
| bm25 | c10 | Answer | C10 | — |
| bm25 | c14 | Answer | C11 | — |
| bm25 | c17 | Answer | C11, C12 | — |
| bm25 | c22 | Answer, All cited, Exact sources, Both | C20 | — |
| graph_fusion | a04 | All cited, Exact sources | A05 | — |
| graph_fusion | a05 | Answer | A01, A02 | — |
| graph_fusion | a06 | Abstention | — | A01 |
| graph_fusion | a08 | Answer, Both | A08 | A08 |
| graph_fusion | a10 | Answer, Both | A10 | A10 |
| graph_fusion | a14 | Answer, All cited, Exact sources, Both | A13 | — |
| graph_fusion | a15 | Answer, Both | A13 | A13 |
| graph_fusion | a16 | Answer, All cited, Exact sources, Both | A15 | — |
| graph_fusion | a17 | Answer | A11, A12 | A11 |
| graph_fusion | a20 | Answer, All cited, Exact sources, Both | A18 | — |
| graph_fusion | a21 | Answer, All cited, Exact sources, Both | A18 | — |
| graph_fusion | b12 | Abstention | — | B06 |
| graph_fusion | b15 | Answer, Both | B11 | B11 |
| graph_fusion | b16 | Answer, Both | B13 | B13 |
| graph_fusion | b18 | Abstention | — | B15 |
| graph_fusion | b19 | Answer, Exact sources, Both | B16 | B16, B20 |
| graph_fusion | b22 | Answer | B18 | B18 |
| graph_fusion | b23 | Answer | B17, B19 | — |
| graph_fusion | b24 | Abstention | — | B16 |
| graph_fusion | c02 | Answer | C01 | — |
| graph_fusion | c03 | Answer, All cited, Exact sources, Both | C04 | C03 |
| graph_fusion | c10 | Answer | C10 | — |
| graph_fusion | c20 | Answer, Both | C19 | C19 |
| graph_fusion | c22 | Answer, All cited, Exact sources, Both | C20 | — |

Counts overlap across checks. This decision applies to the recorded fixture only.
