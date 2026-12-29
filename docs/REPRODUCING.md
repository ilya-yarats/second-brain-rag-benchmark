# Reproducing the benchmark

Run commands from the repository root. Use the saved results to audit the experiment. Generating fresh replies is optional. The two paths have different hardware and dependency requirements.

## Offline replay

Use Python 3.11 or later. No installation, model weights, network connection or API credentials are required.

```sh
python3 -B verify_release.py
```

The [entry point](../verify_release.py) runs each study's checks in order and stops at the first failure. It then runs the full test suite. It never starts a model download or rewrites a result file. Check the exit status and the final confirmation. If a comparison fails, inspect the named file against a clean copy of the same release before regenerating anything.

For a shorter check, pick one command.

```sh
python3 -B inspect_case.py b23
python3 -B inspect_case.py a05 --method bm25
python3 -B capstone_score.py --check
python3 -B -m unittest -q
```

The first two print the original notes and citations for one question. The third checks the final run, including the HTML viewer. The tests independently rebuild the first study's scorecard and chart in a temporary folder. The original dense ranking comes from the saved log. Replay checks the rank fusion without running MiniLM.

The 13 experiment reports are indexed in the [guide](../README.md#experiment-guide). Open each downloaded HTML viewer in a browser. No server is required. The first viewer has an optional TypeScript build described below.

## Model setup

Fresh generation uses MLX on Apple silicon. The original environment used Python 3.11.14 on an Apple M1 Pro. Use the pinned [requirements](../requirements-macos.txt) in a new environment. The setup commands here need network access unless the packages and weights are already cached. All offline checks above skip setup.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-macos.txt
```

[models.py](../models.py) pins revisions, byte counts and SHA-256 digests. Use a dedicated model folder. Omit the first line of either pair below for a populated cache. A verification command with `--check-only` never downloads missing files.

For the original comparison, obtain MiniLM and the 1.5B reader (approximately 1 GB).

```sh
python models.py --models models
python models.py --models models --check-only
```

For both local readers, obtain Qwen2.5 Instruct 1.5B and 3B, 4-bit (approximately 2.6 GB in total). The reader-only option skips MiniLM. Experiment 13 uses only the verified `reader3` directory.

```sh
python models.py --models models --readers-only
python models.py --models models --readers-only --check-only
```

After setup, keep model execution offline.

```sh
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
```

## Final comparison

Use a fresh folder to keep the published inputs separate from new replies. With the cached 3B reader, run the following commands.

```sh
set -e
OUT=$(mktemp -d)
python capstone_run.py --models models --out "$OUT"
python capstone_score.py --folder "$OUT"
python capstone_score.py --folder "$OUT" --check
cmp "$OUT/observations.json" results/capstone/observations.json
```

The run writes 200 ordinary drafts, 200 prepared drafts and a separate set of masked scores. The last command compares decisions and masked margins while excluding batch timings. A different runtime can change logits or decoding close to a tie. Preserve both logs and inspect the changed questions if they differ. See [Experiment 13](../EXPERIMENT-13.md#reproduce) for scope and controls.

## Original benchmark

With MiniLM and the 1.5B reader cached, use a fresh output directory. The benchmark warms up search before ten shuffled passes. The reader alternates the order of BM25 and three-way fusion.

```sh
set -e
OUT=$(mktemp -d)
python benchmark.py --models models --repeats 10 --out "$OUT"
python reader.py --models models --out "$OUT"
python report.py --out "$OUT"
```

Compare the new report with the [original scorecard](../results/REPORT.md). A lightweight timing run of the lexical methods alone is available with `python3 -B benchmark.py --out run/lexical`. That command writes new files. Calling `report.py` or `chart.py` with default paths regenerates tracked summaries. For the other studies use the commands in each [experiment report](../README.md#experiment-guide).

## Original viewer

To compare the first viewer with its TypeScript source, install the pinned compiler once with npm. Node.js and npm are optional for the rest of the release. Only the install needs package access.

```sh
npm ci --prefix review --ignore-scripts
npm run check --prefix review
```

The optional `npm run build --prefix review` command rewrites [results/review.html](../results/review.html). The [builder](../review/build.py) checks the recorded note ranks before embedding labels and replies. Viewer edits in a browser do not change the stored scores.

## Starter compatibility

The [optional integration check](../compare_starter.py) renders the fictional notes as linked Markdown in a temporary folder. It verifies the checksum of the pinned upstream retrieval script before running it. The original log-TF comparison matched all 60 answerable top-five rankings and first relevant ranks. The other retrieval methods use separate implementations.

```sh
git clone https://github.com/ilya-yarats/building-a-second-brain.git run/starter
git -C run/starter checkout --detach a7b49faf051ff9d1cae6395985baf191b19a35bd
python3 compare_starter.py run/starter/profiles/agentic/overlay/scripts/retrieval_eval.py
```

The clone requires a network connection and a new destination. Skip it when working only with the local benchmark.
