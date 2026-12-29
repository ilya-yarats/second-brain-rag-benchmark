# How the benchmark works

[README](../README.md) · [Experiment 13 protocol](../EXPERIMENT-13.md) · [Inspect a two-note case](../results/capstone/review.html#case=q085)

![The final experiment runs one search, generates two drafts and compares five policies. Each branch can select references and check the proposed answer.](architecture.svg)

## What the diagram counts

The two columns share a search result. Each question generates two drafts. A labelled box with a score is a policy that can be evaluated on its own. Following an arrow reuses the draft above it. Each score requires the reference text and the exact set of supporting notes. The denominator is the same 140 answerable questions throughout. Another 60 questions test abstention.

| Stage | Code | What crosses the boundary |
|:--|:--|:--|
| Assemble | [capstone_run.unpack](../capstone_run.py) | Shuffle synthetic records and questions independently. Keep references and case types in a separate labels object. |
| Retrieve | [search.Index.bm25](../search.py) | Rank all 450 titles and bodies using the query. Pass the top five in order to both paths. |
| Prepare | [capstone.prepare](../capstone.py) · [prose_rules](../prose_rules.py) | Restrict notes by title phrases. For dated queries require one active period. Shorten a lookup to one rule when a separate assignment distinguishes its rows. |
| Generate | [reader.prompt](../reader.py) · [pointer_run.prompt](../pointer_run.py) | Base sees five numbered notes. The other draft sees eligible sentences with sentence numbers. The reader receives neither the case type nor the answer key. |
| Select | [posthoc_run.select](../posthoc_run.py) | Look for the proposed answer as a span and rank supporting sentences or linked pairs. Preserve the answer text. |
| Check | [capstone.check](../capstone.py) | Require a unique eligible numerical span with its source. Check the link and withhold unresolved competing amounts. Emit an uncited UNKNOWN on rejection. |
| Evaluate | [capstone_score](../capstone_score.py) | Rebuild prompts, decode the saved replies, then apply labels. Count answer text, exact notes, both, refusals and released responses separately. |
| Inspect | [capstone_view](../capstone_view.py) | Show retrieved notes, model drafts, decisions and expected answers after evaluation. |

## Trace the two references in q085

[Open q085](../results/capstone/review.html#case=q085) and expand the raw responses. The request is about the Starling Ledge halo survey.

1. The assignment in **d150** says the survey uses the Cirrus preset.
2. The table in **d149** specifies 25 seconds for Nimbus and 46 seconds for Cirrus. Base answers 25 seconds without a citation.
3. The second draft answers 46 seconds. Prepared pairs d149 with **d271**, a note about the smaller dome. The text is right but the note that identifies the preset is still missing.
4. Combined retains d149 and uses d150 to justify the link. Both sources now match. That documents how the program selected the references. The reader's internal use of each note remains unknown.

At [q141](../results/capstone/review.html#case=q141) the same final check suppresses a correct 35-minute answer. A different 60-minute limit applies to adults. The comparison uses the unit as a warning and can confuse distinct conditions.

## Inputs that stay outside the primary comparison

- [Experiment 12](../EXPERIMENT-12.md) supplied one fixed threshold for a separate check of disputed numbers. The diagnostic invoked the reader on 176 distinct statements with the numbers hidden. The five primary policies never consult its output.
- The [ideal-draft check](../results/capstone/perfect.json) substitutes the known reference answer to isolate the checker. These 140 inputs are excluded from the reader scores.
- The [first experiment](../EXPERIMENT-1.md) compares seven search methods on a different dataset. Its hybrid rankings, dense model and note links are absent from the final run.

## Replaying the evidence

The [corpus digest](../data/capstone.sha256) identifies the final input. The [raw log](../results/capstone/raw.json) records prompt fingerprints, contexts, model revision, original replies, timings and masked scores. The [replay](../capstone_score.py) recomputes the [case decisions](../results/capstone/observations.json) and the [aggregate results](../results/capstone/metrics.json) from that log. See [reproduction](REPRODUCING.md) for a dependency-free check and separate generation commands.
