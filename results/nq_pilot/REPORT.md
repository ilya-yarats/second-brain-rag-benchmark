# Does this paragraph actually support the answer?

Series 2 · Local pilot on 20 real search questions and 60 Wikipedia paragraphs

For *Sacrifice* by Elton John, a [paragraph about the tour](https://en.wikipedia.org/w/index.php?title=Sacrifice_%28song%29&oldid=833955469#Overview)
names the right album. It says he played the song while touring in support of it.
That alone cannot establish which album contains the track. The opening paragraph
explicitly gives the track's album. Both pass a text match.

The pilot separates **finding an annotated paragraph** from **supporting a specific
answer**. It freezes existing human short answers so the verifier has no role
in generating them. All results refer to article snapshots, including questions
about the incumbent, the next movie or the latest win.

## What changed when the answer was known?

Each method selects one of three paragraphs in the same article. The baseline
is the unchanged [v1.0.0 BM25](../../search.py) with title and paragraph indexed
and the question as query. The second method moves paragraphs containing the
normalized answer to the front, preserving BM25 order within each group.

| Top choice | Same as proposal source | Agrees with other annotators | Clearly supports | Unclear | Insufficient | Agreement **and** clear support |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 15/20 | 13/19 | 12/20 | 4/20 | 4/20 | 10/19 |
| Answer mention first | 19/20 | 16/19 | 14/20 | 6/20 | 0/20 | 12/19 |

Only four top choices changed. Two went from insufficient to clearly supported
(the sitcom character and the movie actress). Two went from insufficient to
unclear (a phased hotel opening and the scope of a training claim). The answer
is extracted from the original paragraph by construction. Giving the reranker
that answer makes recovering its source unusually easy.

**Location.** All 60 candidate locators reconstruct against the pinned shard.
Each cites an article revision, candidate index and half-open token range.
This is local resolution, with no live URL availability test. The first measure
uses the original long answer. The separate reference accepts any long-answer
candidate chosen by at least two of the four other annotators, regardless of
short-answer wording. Three questions have two accepted locations. The training
question has none and drops out of that denominator. For the Eagles question
the accepted location falls outside the panel, so at most 18/19 are reachable.
An unchosen paragraph can still support the answer.

**Support.** A provisional reading used only question, proposed answer, title
and one paragraph. [Reasons for all 60 judgments](audit.tsv) were recorded
before inspecting the predictions and source roles. S means the relationship
is supported, N means insufficient or incompatible evidence, and U means a
material issue of scope or interpretation remains. These are single-pass
judgments, separate from the original Natural Questions annotations. There
are 22 S, 31 N and 7 U. N does not imply that the answer itself is false.

* Four of the 16 reference matches for the second policy remain unclear.
  The [hymn](https://en.wikipedia.org/w/index.php?title=What_a_Friend_We_Have_in_Jesus&oldid=831327264)
  credits different people for the poem and tune. The query asks who wrote
  the song. All four other annotators selected that paragraph.
* Both policies pick two supported passages outside the accepted locations.
  Across all 60 pairs, 3 of the 20 designated neighboring passages support
  the answer. One [neighbor](https://en.wikipedia.org/w/index.php?title=Gallbladder&oldid=821194740#Structure)
  gives the same location in different words. The string check misses it.
* Of 11 alternative paragraphs repeating the answer in 10 panels, seven
  support it, three lack evidence and one is unclear.

## Can an independent reader catch false approvals?

The frozen Qwen2.5 3B Instruct 4-bit reader sees one passage and a proposed
answer per call. No generation history, demonstrations, references or other
passages are provided. Only S is an approval. U or invalid output goes to review.

| Provisional reading | Total | Text match approves | Reader approves | Reader rejects | Reader requests review |
|---|---:|---:|---:|---:|---:|
| Supported | 22 | 21 | 16 | 1 | 5 |
| Insufficient | 31 | 3 | 1 | 27 | 3 |
| Unclear | 7 | 7 | 5 | 1 | 1 |

There were no invalid outputs. The reader approved fewer insufficient passages
(1 vs 3) and also fewer supported ones (16 vs 21). It approved 5 of 7 unclear
cases. On the 20 mention-first top choices it would pass 12 supported and four
unclear answers, withholding two supported and two unclear ones. I would keep
the reader as a review signal. This run gives little reason to trust it to
automatically resolve ambiguity.

The remaining unsupported approval, passage `f344992c`, mentions the somatic
nervous system and muscle fibers. It never establishes the universal classification
asked for. The separate [tour example](inputs.json) is `791a0377`. The reader
asked for review there.

## Controls and limits

* With both title and paragraph removed, the same 20 proposals produced
  15 rejections, five requests for review and zero approvals. This checks a
  simple failure mode. It cannot exclude exposure to Wikipedia or NQ during
  pretraining. All article titles, questions and passage texts are distinct
  at their respective levels. No complete question occurs in its passages
  and no complete proposed answer occurs in its question after normalization.
* The reader sees the title. Two titles include the proposed answer.
  Excluding those panels leaves 18 S, 30 N, 6 U. Text matching approves
  17, 3, 6 respectively and the reader approves 13, 1, 4.
* With a stricter three-vote reference, agreement goes from 10/13 to 11/13.
  Including two extra third passages that also happen to border the original
  section gives 3 supported neighbors out of 22. These and the title exclusion
  are descriptive follow-ups to the [fixed protocol](../../docs/plans/nq-evidence.md).
* Panel construction uses the original location, answer and vote strata.
  The four other votes stay hidden at prediction time. They influence sampling.
  The 60 pairs share 20 questions. This small, enriched validation slice gives
  no population estimate, full-retrieval score or estimate of generated answer
  accuracy. No live system was changed.

## Independent spot check

A second reviewer read seven deliberately selected passages from the inputs
before seeing the key, first judgments or predictions. The review was performed
on commit `b9233d26cd47591e5e778848ab0488aefb51099c`. The reviewer also
reconstructed all 60 passages and independently confirmed the top-choice counts.

| Passage | Initial | Second | Issue |
|---|---|---|---|
| `791a0377` | N | U | Concert tour vs album membership |
| `7f6abc6f` | S | S | Explicit fusion definition |
| `f344992c` | N | N | Missing classification |
| `abc8689d` | U | U | Two opening dates |
| `b54f5e42` | S | S | Paraphrased location |
| `8e2a768b` | U | U | Lyrics vs tune |
| `bd687007` | S | U | Two clubs mentioned near a reference to a home stand |

Both disputed passages received U from the reader. Neither ranked first under
either policy. Substituting both second readings gives 21 S, 30 N and 9 U.
Among those 30 N, text matching approves two and the reader approves one.
All top-choice results are unchanged. The original ledger is preserved.
Five agreements in seven targeted examples cannot estimate overall reliability.

The next useful check is a fresh article split with independently proposed
answers and two blinded readings per passage. Keep multiple valid sources and
report unresolved cases separately.

[Replay instructions, provenance and data license](README.md) ·
[Per-passage results](pairs.json) · [Raw reader outputs](reader.json) ·
[Counts](metrics.json) · [Source key](references.json)
