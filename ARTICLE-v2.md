# Can local RAG back up its answers?

*Ilya Yarats   /   Second Brain RAG Benchmark   /   Research report   /   Series 2*

I asked a local reader for the capital of Canada. It answered Ottawa and cited passage 1. The answer matched the reference. There was no passage 1. I had deliberately given it an empty context.

That was one of five attempts to cite an absent passage in 50 empty trials. A simple source-number check blocked all five. The harder question was what to do when a citation exists and still fails to support the answer.

### Seven studies of local question answering

In the last study I compared four retrieval-augmented generation (RAG) pipelines on 500 queries new to this project from [Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/). I varied how we found five passages and whether a second reader could veto an answer. BM25 is the keyword baseline. The alternative pairs semantic search with reranking.

| Pipeline | Exact + support / 400 | Unsupported / 500 |
|---|---:|---:|
| BM25 | 96 | 27 |
| Better search | 118 | 29 |
| BM25 + check | 87 | 9 |
| Search + check | 107 | 9 |

*Figure 1. Each bar starts at zero. Scales differ by column. The first measure uses the 400 questions with short references. The second counts all 500, including questions with no answer on their assigned page.*

> **The combined system returned almost as many answers as BM25, 259 versus 266. Unsupported answers fell from 27 to nine.** It still delivered 46 answers whose evidence was inconclusive.

### What I would change

I would keep the source-number check and test the paragraph checker in review mode. Checking alone reached the same nine unsupported deliveries as the combined system while returning 47 fewer answers.

The combined system missed one target. Search found the annotated paragraph in the first five results on 82.5% of reference questions, short of the 85% required to advance.

---

## What did the first five studies rule out?

### A matching phrase can describe a different relationship

The [20-question pilot](results/nq_pilot/REPORT.md) started with a known short answer and three candidate paragraphs. One question asked which album contained a song. A paragraph named the album while describing a tour. Playing a song on that tour does not establish that the song appears on the record. Moving answer mentions to the front improved recovery of the proposal source from 15 to 19 cases, yet only 14 of those top choices clearly supported the answer.

### It matters what reaches the filter

In the [first 200-question run](results/nq_200/REPORT.md), 165 replies declined and 31 failed the required format. Only four proposals reached verification. The [next study](results/nq_generation/REPORT.md) compared four readers on 200 different questions. In the planned Qwen 1.5B and 3B comparisons, requesting JSON added an average of 29.25 exact, supported answers per 160 reference questions and 44 unsupported deliveries per 200. With ordinary JSON the exploratory 7B reader gave 45 exact, supported answers and 12 unsupported deliveries. SmolLM3 3B answered more often, yet 74 of its 183 deliveries lacked support. We chose Qwen 7B for a fresh sample.

### Asking for proof can cost most of the useful answers

| Qwen 7B pipeline | Exact + support / 160 | Unsupported / 200 |
|---|---:|---:|
| No check | 40 | 9 |
| Quote + check | 6 | 0 |
| One sentence | 32 | 5 |
| With neighbors | 33 | 5 |
| Whole paragraph | 34 | 4 |

*Figure 2. The [quote experiment](results/nq_quote/REPORT.md) generated new text for the quote request. The [window experiment](results/nq_sentence/REPORT.md) reused the original proposals. Each column has its own scale, starting at zero.*

For the 7B reader, only 15 answers survived strict quote matching followed by verification. Zero unsupported deliveries sounds encouraging until we see that this retained six of 40 exact, supported answers by count. Passing a whole paragraph to the checker preserved 34. Adding neighbors to one sentence yielded one additional exact, supported answer, with the same number of unsupported deliveries. We carried forward the full paragraph and retested it on new questions.

---

## What counts as a useful answer?

The final study used [Natural Questions](https://research.google/pubs/natural-questions-a-benchmark-for-question-answering-research/), a collection of real English search queries paired with Wikipedia snapshots. From 4,284 public training records we selected 400 questions with one short answer in an indexed paragraph and 100 with no annotated answer on their assigned page. A different article could still answer a question in the second group.

### A new sample with a known search boundary

We excluded earlier example IDs, article titles, revisions and normalized paragraph texts, and filtered near-duplicate questions by token overlap. A fixed hash order selected the sample. The index included those 500 pages plus 1,368 other pages. It held 46,708 distinct paragraphs, each with 16 to 180 non-HTML tokens. Every reference paragraph was available. Retrieval still had to find it. This design measures search inside a limited collection with unusually good source availability.

### Two changes, four ways to answer

A four-bit Qwen2.5 7B reader saw the first five passages and was asked for JSON with a short answer and source number, or two null fields. We compared BM25 with one search alternative selected on earlier questions. In each arm we also tested a Qwen2.5 3B checker that saw only the question, proposed answer, title and cited paragraph. It could withhold a proposal, never rewrite it. We kept 203 malformed BM25 replies and 148 malformed search replies as failures. No retries or repairs were allowed.

> **Example of the scoring rule.** A correct answer backed by an alternative passage earns exact-answer and evidence credit. It misses the annotated location. A correct name next to an unrelated claim can earn exact-answer credit alone.

Following the distinction between answer correctness and citation quality in [ALCE](https://aclanthology.org/2023.emnlp-main.398/), we tracked these outcomes separately. Each distinct proposal and source received two blinded readings. Both had to find clear support for S or insufficient evidence for N. Any disagreement or partial support counted as unresolved (U). An answer got exact credit only if its normalized wording matched the reference.

### What would justify moving forward?

The [locked design](docs/plans/nq-final.md) required half as many unsupported deliveries, at least 90% of the baseline count of exact supported answers, an annotated top-five hit on 85% of reference questions and zero deliveries in 50 empty controls. The main test paired unsupported outcomes by question. Secondary intervals use 10,000 paired bootstrap draws within the two sample groups. We used a two-sided exact McNemar test at the 5% level. With 500 questions, the planned chance of detecting a true halving ranged from 42% to 97% across three scenarios for how often the two pipelines would fail on different questions.

---

## A search can fail inside the right page

Where was the 2016 film [Pete's Dragon](https://en.wikipedia.org/w/index.php?oldid=837925152) shot? BM25 returned five passages from the correct article. None was the annotated passage. After semantic retrieval and reranking, all five results still came from the same article. This time the annotated paragraph ranked first.

We tested six searches on the 200 questions from the quote study. BM25 scores shared terms. [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) embeds queries and paragraphs independently. [Reciprocal rank fusion](https://research.google/pubs/reciprocal-rank-fusion-outperforms-condorcet-and-individual-rank-learning-methods/) combines the two top-100 lists with a rank constant of 60. We repeated each search with a [TinyBERT cross-encoder](https://huggingface.co/cross-encoder/ms-marco-TinyBERT-L2-v2) scoring its first 20 query-passage pairs together.

| Search method | Hits / 160, development | Hits / 400, transfer |
|---|---:|---:|
| BM25 | 112 | 255 |
| MiniLM | 139 | 325 |
| Fusion | 134 | 307 |
| BM25 + rerank | 135 | 303 |
| MiniLM + rerank | 143 | 330 |
| Fusion + rerank | 141 | 326 |

*Figure 3. Annotated paragraphs in the first five. Columns have separate scales starting at zero. The [selection rule](docs/plans/nq-v2-release.md) chose reranked MiniLM on development data. Transfer results could not change that choice.*

### Where did the 75 extra hits come from?

In development, BM25 already had the right article for 36 of the 39 new hits. On transfer, reranked MiniLM gained 87 hits over BM25 and lost 12, a paired gain of 75 [57, 93] across 400 questions with a reference. On 70 of those 87 gains, the correct article was already present. Among the selected method's 70 remaining misses, 60 still had the correct article in the top five.

> **Reranking needs its own test.** Reranking MiniLM brought the correct paragraph to first place 32 more times on balance. It added just five net hits within the first five. The reader saw all five, so we need a direct dense-only answer comparison to learn what those rank changes bought.

---

## Which change prevented unsupported answers?

The two interventions acted at different stages. Switching the search method added 66 deliveries and 22 exact, supported answers over BM25. It also introduced 17 unsupported deliveries and avoided 15 others. The paragraph check removed 20 of the 29 unsupported answers from the new search, along with 11 exact, supported ones.

### The primary comparison

Of 27 unsupported baseline deliveries, 21 disappeared with the combined system. Six remained and three new ones appeared. The difference was 18 fewer unsupported deliveries per 500, with a paired 95% interval of 9 to 28 fewer. The two-sided exact test of the 21 versus three discordant questions gave p = 0.00028. This tests whether rates differ. The interval still allows a reduction smaller than half. The unsupported share of delivered answers fell from 10.2% to 3.5%.

| Pipeline | All deliveries / 500 | Unresolved / 500 |
|---|---:|---:|
| BM25 | 266 | 54 |
| Better search | 332 | 74 |
| BM25 + check | 212 | 41 |
| Search + check | 259 | 46 |

*Figure 4. Each column starts at zero with its own scale. Grouping unresolved with unsupported gives 81 questionable deliveries for BM25 and 55 for the combined system. BM25 with the checker had 50.*

### How much did grading matter?

The two blinded readings agreed on 430 of 453 distinct cases. Using either reading alone, unsupported counts fell from 27 to 11 or from 28 to 10. The direction held even though some judgments differed.

### Did the system simply answer less often?

As a diagnostic, we calculated the expected result of randomly keeping 193 deliveries on reference questions and 19 on page-specific nulls in every arm. Unsupported counts averaged 21.5 for BM25 and 7.3 for the combination. This controls for volume and group mix. It cannot equalize the difficulty of the answered questions.

### More useful answers, with uncertainty

The combined system gained 30 exact, supported answers and lost 19. Its net gain of 11 had a 95% interval from -2 to 25. Requiring the annotated location as well reduced the net gain to three, from 82 to 85. Of 107 exact, supported deliveries, 22 cited an alternative passage. None of the nine exact, supported answers lost when checking BM25 returned as a success in the combined arm. Its gains came on other questions.

---

## What a reader should be able to check

### A real source can still be the wrong evidence

Asked where [Anne of Green Gables](https://en.wikipedia.org/w/index.php?oldid=843402830) takes place, the baseline gave the reference answer, Prince Edward Island. The cited paragraph mentioned couples traveling there for weddings. It establishes a connection to the book's fans. It never states the setting of the story. Both readings marked it unsupported. Neither search surfaced the annotated paragraph in its first five. The new system cited a paragraph about the real farmhouse. The checker accepted it. The evidence readings left it unresolved.

Another question asked who played [a character in a TV series](https://en.wikipedia.org/w/index.php?oldid=811895818). The combined system found the annotated paragraph but returned the character's name instead of the actor's. This is one of seven cases in which it cited the annotated paragraph and still gave an unsupported answer.

> **A practical review screen should show the question, the answer and the passage side by side.** Check whether the paragraph connects the right person or object to the relationship being asked about. A green indicator for an existing source would have missed both failures.

### Where the evidence runs out

The 500 questions were new to this series. They came from the public training split and could have appeared during model training. Each has one annotation. A narrow answer string can miss a valid paraphrase, while a single reference may omit a second valid citation. The sample excludes tables, multiple short answers and yes/no questions. A null applies to its original page.

The reader and verifier belong to the same family. Two blinded readings can share a mistake. Treat the labels as research judgments pending external replication. The comparison covers English, short answers, a finite index and one citation. It cannot establish that the model used the cited passage or that the method transfers to private documents, long answers or multi-source reasoning.

### The next experiment

Of the 70 questions where the new search missed, 60 already had the right page. I would test a second search within those pages using the same five passage slots and a fixed token budget. The system would have to choose which pages to revisit without the answer key. I would compare it with ordinary dense retrieval on new material and include a separate external review of uncertain cases.

### Reproduction and credit

The [release guide](results/nq_final/README.md) includes the offline replay, checksums and local inference steps. The [source record](results/nq_final/SOURCES.md) identifies the pinned shards and transformations. Natural Questions (Kwiatkowski et al., 2019) and Wikipedia contributors supply the questions and historical passages, adapted under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). See each saved revision for the article's contributors.
