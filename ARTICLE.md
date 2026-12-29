# How an unsupported answer got two real citations

*What I learned from 13 experiments with local retrieval-augmented generation*

I asked a small language model how many paddlers could join a night tour at a fictional place called Kelp Brocade. It answered **13**.

The answer came without a citation. I had written a program to fix that. It searched the five notes the model had seen, found two passages and attached both. Here’s what they said.

> The morning outing has room for no more than 6 paddlers.

> The maximum for any lagoon outing is 13 paddlers.

The first note was about the right place at the wrong time of day. The second was about a different place called Citrine Bar. The notes gave no limit for a night tour at Kelp Brocade.

I had made an unsupported answer easier to trust.

I went back through the [200 questions in my final experiment](EXPERIMENT-13.md). On 60 of them, the records either lacked the requested fact or disagreed about it. The ordinary system answered 57 anyway. Of those 57 replies, 34 cited at least one retrieved note. After I ran the citation program, **all 57 had a citation**. The answers themselves hadn’t changed.

That was awkward because the same program also fixed a lot of genuine citation errors. I needed a way to tell those two effects apart.

[Inspect the night tour question](results/capstone/review.html#case=q013) · [See the underlying decisions](results/capstone/observations.json)

## The first clue was a seven-minute rule

I started with a practical question about searching a collection of linked notes. If one note identifies the right rule and another gives the answer, can a reader follow the connection and show me both?

In the [first experiment](EXPERIMENT-1.md), I used 60 fictional notes and 72 questions. Hybrid search put all the necessary notes in the top five for 59 of the 60 answerable questions. The local Qwen2.5 1.5B reader got the answer text right 26 times. Only 16 replies also cited exactly the right notes.

Twelve questions required two notes. Search found both for eleven questions. The reader never cited both.

One reply said [90 minutes](results/review.html#case=b23), the correct grace period for temporary storage during a recovery drill. Its citation pointed to a completely different policy giving someone seven minutes to acknowledge an alert.

I froze the search results. On four questions where the model had left out one of two notes, I even [gave it both reference sentences](EXPERIMENT-2.md). It got every answer right. It still cited just one note each time.

I tried [a source field for every step](EXPERIMENT-3.md). The larger reader struggled with the output format. I tried [numbering the sentences](EXPERIMENT-4.md). That helped overall, but the 3B reader still never cited both required notes on any of the twelve two-note questions in the hybrid run.

I also caught the 1.5B reader answering a question about the length of a route with “12 metres.” The notes never gave the length. My prompt did, in a formatting example. When I changed the examples, the answer became “47 litres.” On [192 fresh questions](EXPERIMENT-5.md), the 3B reader returned an example verbatim six times. Every copy came with a citation.

## What happens when the evidence changes?

A reader might use a fact without citing it. To test that, I [changed the connecting fact](EXPERIMENT-6.md), swapped the values in the lookup table, then did both. The direct 3B reader followed all four versions on just one of twelve questions. In that case, it kept getting the microscope filter color right without citing the note that identified the microscope.

Sometimes I didn’t even have to change a fact. [Reversing two sentences](EXPERIMENT-7.md) changed the answer in 26 of 48 comparisons built from those twelve questions. The reader matched the expected text 13 times when the relevant rule came first and 31 times when it came last.

Dates created another trap. After I [removed the current policy](EXPERIMENT-8.md), the 3B reader returned the retired value on four of twelve questions. When I [added a scan date](EXPERIMENT-9.md) to a set of dated passages, the reader went from identifying both endpoints in 13 of 24 passages to eight. The scan had changed nothing about when the rules applied.

So I moved some work into code. I tried finding references after generation, then checking whether those references actually applied to the question. The [citation selector](EXPERIMENT-10.md) recovered both sources for all eight correct two-note answers in one familiar set. But when I deliberately supplied wrong answers, it still found both expected note IDs in 40 of 48 cases.

A [word-based checker](EXPERIMENT-11.md) caught those 40 cases. On a [new set of 16 questions](EXPERIMENT-12.md), I asked it to flag a real contradiction and accept a similar rule for a different subject. It passed 12 pairs. Replacing one subject with a synonym left a single pass.

## One last test on 200 new questions

I fixed the evaluation rules and the code before opening the two new sets of questions. Together they covered 20 themes and 450 short, fictional records. I ran BM25 search once per question. Both drafts started from the same five notes and used the same local 4-bit Qwen2.5 3B Instruct model.

![Two drafts share a search. The ordinary branch scores 10, 44 and 15 joint passes. The prepared branch scores 71 and 31.](docs/architecture.svg)

The first draft used all five notes. For the second, I narrowed the evidence by title, checked dates where applicable and tried to isolate the right row in a lookup. I also changed the prompt to ask for sentence numbers. I changed both at once, so I can’t separate their effects here.

[Follow the architecture](docs/ARCHITECTURE.md) · [Read the decision rules](EXPERIMENT-13.md#decision-protocol-before-opening-the-new-questions)

## Which version would I use?

Of the 200 questions, 140 had a supported answer. I counted a joint pass only when the text and the complete set of notes matched the reference. The other 60 required an explicit refusal without citations.

| What I returned | Exact text /140 | Text + sources /140 | Correct refusals /60 |
|:--|--:|--:|--:|
| Ordinary RAG | 52 | 10 | 3 |
| Same text, new citations | 52 | 44 | 3 |
| Original draft after checking | 15 | 15 | 60 |
| Prepared draft with new citations | 81 | 71 | 11 |
| Prepared draft after checking | 31 | 31 | 60 |

The prepared draft gained 65 joint passes over ordinary RAG and lost four. On the 50 questions that required two notes, it got the answer and both sources right 18 times, up from three. I’d use it to help someone review the evidence. It still answered 49 questions where it should have declined.

The final check could genuinely help. In a [telescope survey](results/capstone/review.html#case=q085), the first draft chose 25 seconds, the setting for Nimbus. The prepared draft found the correct 46 seconds but cited a note about the size of the dome. Checking the link recovered the missing note that assigned the survey to Cirrus. Across all 50 two-note questions the check left ten joint passes.

Then came the [cave tour](results/capstone/review.html#case=q141). Children took 35 minutes. Adults took 60. Both drafts gave the correct answer for children and the right source. The checker saw two durations and blocked the answer.

I tested the checker again with **all 140 correct answers supplied up front**. Only 57 survived with the right sources. It blocked every one of the 50 straightforward single-note answers. Each had a nearby, different quantity in the same units.

## The result I almost celebrated

The strict system declined all 60 questions that called for a refusal. It also declined 108 questions that had answers. Its only text mismatch among the 32 answers it gave was [“22 seconds per image”](results/capstone/review.html#case=q065) against “22 seconds,” with the right source.

Before the run, I’d required the combined system to deliver at least 90% as many exact answers as ordinary RAG. That meant 47. It delivered 31. I kept the ordinary system as my reference.

The scoring rule matters. Ordinary RAG gave the correct number without the unit 50 times. In a separate check that accepted bare numbers while still requiring the exact sources, ordinary RAG passed 13 of 140 questions and the prepared draft passed 100. The strict system stayed at 31.

I also tried a [softer check](results/capstone/REPORT.md) using a threshold I fixed before this run on the original wording from Experiment 12. It recovered 18 more correct answers with their sources, but it let through two answers with missing evidence and one unresolved conflict. I kept that result separate from the main comparison.

These were short English records with repeated patterns and numerical answers. A personal archive would be a different test. What I’m taking with me is a question I can ask of any citation feature.

**When the system gives an answer it should have withheld, how often does my code make that answer look better supported?**

I’d measure that before counting another link.

[Explore all 13 experiments](README.md#experiment-guide) · [Reproduce the results offline](docs/REPRODUCING.md#offline-replay)
