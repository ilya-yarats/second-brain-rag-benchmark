# Run Second Brain

A local FastAPI service answers English questions over [60 fictional notes](../data/notes.json). One configuration runs a small extractive model on CPU. The other configuration runs Qwen on Apple silicon. Both return up to five ranked notes, citation flags and a trace ID. [Compare measured results](../results/service/README.md).

## Start the monitored demo

Run these commands from the repository root with Docker Compose. The initial build downloads the public model and checks both files against pinned SHA-256 digests. Keep the ports on loopback. The demo has no login.

```sh
docker compose up --build -d
python3 deploy/smoke.py
```

1. Open [the console](http://127.0.0.1:8000) and click **Retention**. B01 gives the receipt retention period of 36 hours.
2. Try **Two sources**. Read B17 to identify the environment and B19 for the actual policy. Click a citation to expand the corresponding note.
3. Try **Off topic** to check how the model handles missing evidence. To see a failure, ask the question marked c12 in the [fixture](../data/cases.json).
4. Copy the trace ID into [Jaeger](http://127.0.0.1:16686). Open the **ask** trace and compare retrieval, generation and verification.
5. Run the [evaluation](#check-quality-over-http) to generate traffic. Inspect [Grafana](http://127.0.0.1:3000/d/second-brain/second-brain), [Prometheus alerts](http://127.0.0.1:9090/alerts) and the [raw metrics](http://127.0.0.1:8000/metrics). Allow two scrapes for rates and a rule evaluation for p95.

To shut down and discard demo volumes, run `docker compose down -v`. Jaeger stores traces in memory. Prometheus retains up to six hours of metrics. Grafana allows anonymous viewing on the local host. No alert receiver is configured.

## Run without Docker

Python 3.11 on macOS or Linux is sufficient for the API and its built-in monitor. An OTLP endpoint is optional.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r service/requirements.txt
python -m service.download
python -m uvicorn service.app:app --host 127.0.0.1 --port 8000 --no-access-log
```

The default [TinyRoBERTa SQuAD2 model](https://huggingface.co/deepset/tinyroberta-squad2) uses the [quantized ONNX conversion](https://huggingface.co/onnx-community/tinyroberta-squad2-ONNX/tree/7c9f69b7e6228375169a4553bcfa6639152e3a69) by ONNX Community, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Model weights are downloaded separately and remain unchanged. Inference runs locally.

For a local **generative** reader on Apple silicon, install the additional runtime in the same environment and use a separate cache directory for the [pinned MiniLM and Qwen files](../models.py).

```sh
python -m pip install -r requirements-macos.txt
python models.py --models models/benchmark
SB_MODE=generative SB_MODELS=models/benchmark HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
  python -m uvicorn service.app:app --host 127.0.0.1 --port 8001 --no-access-log
```

## Check quality over HTTP

Use Python 3.11 from the repository root in a second terminal. The evaluator uses the standard library.

```sh
curl -sS http://127.0.0.1:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"How long does the Copperfin receipt ledger retain event identifiers?"}'
python3 -m service.evaluate --out run/cpu.json --min-grounded 22 --min-abstain 10
# With the optional Qwen server running
python3 -m service.evaluate --url http://127.0.0.1:8001 --out run/qwen.json
```

The evaluator reads the answer key outside the API and sends only questions. It checks source contents against the fixture, scores the answer and citations separately and records end-to-end latency. [CI](../.github/workflows/service.yml) runs real CPU inference. Its smoke thresholds allow some variation across quantized CPU kernels. Fewer than 22 joint matches out of 60 or fewer than 10 correct refusals out of 12 fail the job. These are coarse regression checks for this small fixture. The [paired release check](../release_gate.py) covers saved model outputs separately.

## Request path

- **Retrieve.** BM25 ranks the notes for the CPU reader. The optional generative path fuses BM25, MiniLM and link-aware rankings. Only the top five notes reach either reader.
- **Read.** By default, the CPU path combines a single unambiguous linked pair when both notes contribute at least two unique query terms each and share a two-word phrase absent from the query. If the winning span comes from that combined passage, both notes are cited. `SB_PAIRING=loose` lowers the threshold to one term. `SB_PAIRING=off` reads each passage separately. The reader compares spans up to 24 tokens against the no-answer score. Qwen generates up to 32 tokens with greedy decoding and cites numbered notes itself.
- **Verify.** The API withholds candidates with no answer, missing or out-of-range citations, or no verbatim answer span in any cited note. This check can miss an irrelevant or incomplete citation. Only the external evaluator knows the required evidence.
- **Observe.** One worker runs inference on a dedicated thread. The limit is three outstanding calls including queued work. Busy requests get HTTP 429. A 30-second deadline returns 504 while an unfinished native call still holds its slot. Reader exceptions return 503. Empty, oversized or malformed questions return 422. Send a JSON object with one string field `question` of 1–500 characters.

| Endpoint | Purpose |
|---|---|
| `POST /api/ask` | Answer or abstention, sources, trace ID and stage timings |
| `GET /api/status` | Model, outcome counts and last 100 handler durations |
| `GET /health/live` | Web process responding |
| `GET /health/ready` | Reader loaded, index built and warm-up complete |
| `GET /metrics` | Prometheus counters, latency histograms, readiness and in-flight work |

## Operating limits and checks

- [Alert rules](../deploy/prometheus/rules.yml) cover availability, errors, slow requests and repeated failed evidence checks. First check readiness and in-flight work. For latency, inspect the stage breakdown in Jaeger. For evidence errors, rerun the labeled suite and compare the first changed question.
- The API loads only synthetic notes. The Docker build excludes the answer key, prior reports, host model caches and Git history. Questions and model outputs stay out of metric labels and trace attributes. The UI keeps the current result in the page. Operator-supplied endpoints and infrastructure may have their own data retention policies.
- Compose sets `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` to Jaeger's internal HTTP endpoint. Without an exporter the local console still shows timings and trace IDs, but trace lookup requires a running backend. The UI tracks valid calls including failures. Invalid input is excluded.
- This single-process demo has no multi-user isolation, authentication, persistent trace store or external traffic controls. Use only the fictional dataset and keep the ports local.

```sh
python -m pip install -r service/requirements-test.txt
python -m unittest discover -s service/tests -v
docker compose exec -T -w /etc/prometheus prometheus promtool test rules test.yml
```
