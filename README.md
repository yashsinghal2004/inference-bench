# inference-bench

[![CI](https://github.com/yashsinghal2004/inference-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/yashsinghal2004/inference-bench/actions/workflows/ci.yml)

A streaming gateway for serving a language model, and a benchmark harness that measures how many
requests it can answer **fast enough** on a 4 GB laptop GPU.

**Built with:** Python, FastAPI, asyncio, server-sent events, vLLM, Docker Compose, Prometheus,
pytest, GitHub Actions.

## Headline result

On this GPU (GTX 1650), vLLM slows from about 8 ms to 200 ms per output token as soon as two
requests run together. Making the gateway run **one request at a time** raises the number of
requests per second that meet every latency target, up to 1 request per second. **It does not
survive overload.**

<!-- summary:start -->

| requests sent per second | without the limit | with the limit | repeat on new traffic |
|---|--:|--:|--:|
| GPU, 0.25 | 0.043 | 0.219 | not run |
| GPU, 0.5 | 0.027 | 0.390 | 0.014 → 0.432 |
| GPU, 1.0 | 0.000 | 0.192 | 0.003 → 0.364 |
| GPU, 2.0 | 0.009 | 0.019 (**fails**: 20% unfinished) | not run |
| CPU, 0.30 | 0.019 | 0.164 | 0.024 → 0.148 |

<!-- summary:end -->

Figures are requests per second that finished **and** met every target: first token within 1 s, at
most 80 ms per further token, whole answer within 8 s. Each is the mean of three repetitions on one
laptop; the CPU row limits the queue (64 down to 1) instead. Model: Qwen2.5-0.5B-Instruct.

**I found a flaw in my own first confirmation run and fixed it.** It had reused two of the three
traffic schedules it was meant to check. After re-measuring on independent traffic, the gain at
1 request/s fell from 0.49 to between 0.19 and 0.36. [Details](#detailed-results).

## What it does

- **Gateway:** token streaming, admission control, bounded queue, deadlines, cancellation, metrics.
- **Benchmarking:** reproducible random traffic, per-request records, reports rebuilt from them.
- **Reliability:** failure drills for a slow, dead or disconnected backend and for overload.

Batching and caching inside the model server are vLLM's, not this project's.
See [architecture](#architecture).

## Check it in five minutes (no model, no GPU)

```powershell
.\.venv\Scripts\ib.exe smoke          # streaming, cancellation, no leaked capacity
.\.venv\Scripts\ib.exe failure-drill  # unavailable, slow, mid-stream failure, disconnect, overload
.\.venv\Scripts\ib.exe schedule-audit (Get-ChildItem configs\suites\*-v3.yaml).FullName
.\.venv\Scripts\ib.exe report results\20261225T150244Z-gpu-high-v3 --out $env:TEMP\ib-report
.\.venv\Scripts\python.exe scripts\compare.py   # rebuild the table above from raw records
```

The first two use a **simulated** backend and say so. Raw records are in each run's `cells/`
folder. Quality is a separate 24-task suite (`src/inference_bench/bench/quality.py`), too small to
say more than "no large change". Method: [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Detailed results

R1 is stock vLLM; R3 is the gateway running one request at a time. "Old" rows are the first
measurements, kept for the record.

<!-- results:start -->

### 1.0 requests/s offered

| run | R1 compliant / offered | R3 compliant / offered | R1 req/s | R3 req/s [min-max] | R3 per repetition | R3 timeouts | gates |
|---|--:|--:|--:|--:|---|--:|---|
| old, seeds 1-3 | 4 / 234 | 129 / 234 | 0.013 | 0.485 [0.38-0.56] | 34/90, 44/70, 51/74 | 0 | pass |
| old confirm, seeds 2-4 (overlaps) | 2 / 234 | 109 / 234 | 0.007 | 0.409 [0.30-0.49] | 38/70, 44/74, 27/90 | 0 | pass |
| new | 0 / 265 | 52 / 265 | 0.000 | 0.192 [0.12-0.30] | 27/85, 14/90, 11/90 | 0 | pass |
| new confirm (disjoint) | 1 / 233 | 100 / 233 | 0.003 | 0.364 [0.25-0.47] | 23/90, 34/74, 43/69 | 0 | pass |

### 2.0 requests/s offered

| run | R1 compliant / offered | R3 compliant / offered | R1 req/s | R3 req/s [min-max] | R3 per repetition | R3 timeouts | gates |
|---|--:|--:|--:|--:|---|--:|---|
| old, seeds 1-3 | 2 / 324 | 7 / 324 | 0.009 | 0.027 [0.02-0.03] | 3/121, 2/104, 2/99 | 39 | FAIL: 12% not completed (limit 1%) |
| old confirm, seeds 2-4 (overlaps) | not run | not run | | | | | |
| new | 2 / 343 | 5 / 343 | 0.009 | 0.019 [0.00-0.03] | 3/112, 0/103, 2/128 | 69 | FAIL: 20% not completed (limit 1%); FAIL: ranges overlap |
| new confirm (disjoint) | not run | not run | | | | | |

All planned runs are complete.

<!-- results:end -->

**Correction.** The earlier "second seed" confirmation is not independent: two of its three
arrival schedules were identical to schedules in the run it confirmed, because arrivals were
seeded with `suite seed + repetition`. The old records are unchanged and still reproduce their
own numbers; they are labelled legacy. See the
[schedule audit](results/audit-2026-12-25/schedule_audit_historical.json),
[all comparisons](docs/CORRECTED_RESULTS.md) and the
[independent recomputation](results/audit-2026-12-25/measurement_audit.md).

## Legacy measurements (first schedules)

Valid as records of what ran; do not read them as confirmed. Arrival schedules were seeds 1–3.

- [GPU core comparison](results/20261225T061623Z-gpu-core/report.md)
  ([chart](docs/img/gpu_goodput_vs_load.png), [TTFT](docs/img/gpu_ttft_vs_load.png)): at 0.25 and
  0.5 requests/s R3 was ahead of R1, and the
  [corrected runs at those loads](docs/CORRECTED_RESULTS.md) agree.
- [CPU queue of 1 vs 64](results/20261225T080639Z-cpu-admission/report.md)
  ([chart](docs/img/cpu_admission_goodput.png)), 0.30 requests/s.

| other experiment | result |
|---|---|
| Gateway overhead (R2 vs R1) | not detectable in either run |
| Prefix caching off → on (**a vLLM feature**, on by default), repeated 512-token prompts | TTFT p50 1188 → 172 ms; no change on unique prompts ([report](results/20261225T073509Z-gpu-prefix/report.md)) |
| `--model-impl vllm` | does **not** fix batched decode ([report](results/20261225T061217Z-gpu-native/report.md)) |
| Token budget (700) vs one-at-a-time, mixed lengths | 0.58 vs 0.77 completed requests/s |
| 4-bit `bitsandbytes` | **not supported** by this vLLM version; server refused to start |
| Dynamic int8 on CPU | faster first token, **0/24** quality against 18/24, so rejected ([report](results/20261225T105540Z-cpu-int8/report.md), [diagnosis](results/20261226T031358Z-int8-diagnosis/diagnosis.json)) |

CPU and GPU numbers are not an engine comparison.

## Architecture

```mermaid
flowchart LR
  C[client / load generator] -->|SSE| G[gateway: validate, admit,<br/>deadline, cleanup]
  G -->|one attempt| V[vLLM in Docker/WSL2:<br/>batching, KV and prefix cache]
  C -.->|direct, R1| V
  C --> R[(per-request records)] --> P[report]
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), including what vLLM supplies and what this
repository adds.

## Install (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements/cpu.txt -r requirements/dev.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\ib.exe doctor
```

Linux/WSL uses `python3.12 -m venv .venv`, `. .venv/bin/activate` and plain `ib`. For the
offline fixture profile only, install `requirements/fixture.txt` and skip torch.

## Real model

```powershell
.\.venv\Scripts\ib.exe download                                  # pinned revision, ~1 GB
.\.venv\Scripts\ib.exe serve --config configs/gateway-cpu.yaml   # CPU backend
.\.venv\Scripts\ib.exe chat "What is the capital of France?"     # second terminal
.\.venv\Scripts\ib.exe bench configs/suites/cpu-r0.yaml
```

GPU (Docker Desktop with WSL2; the image is about 36 GB on disk):

```powershell
docker pull vllm/vllm-openai:v0.35.0
powershell -ExecutionPolicy Bypass -File scripts\run_gpu.ps1      # GPU experiments, ~2 h
powershell -ExecutionPolicy Bypass -File scripts\run_v3.ps1       # corrected runs and diagnostics
.\.venv\Scripts\ib.exe report results\<run>                       # rebuild tables and charts
.\.venv\Scripts\ib.exe down                                       # remove this project's container
```

The serving stack (`docker compose up`) is in [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Documentation

[Hardware](docs/HARDWARE.md) · [Methodology](docs/METHODOLOGY.md) · [API](docs/API.md) ·
[Decisions](docs/DECISIONS.md) · [Failure analysis](docs/FAILURE_ANALYSIS.md) ·
[Runbook](docs/RUNBOOK.md)

## Status and limitations

| area | state |
|---|---|
| Gateway, measurement and schedule checks | 120 automated tests; fixture failure drills |
| Corrected GPU comparison, 1.0 and 2.0 requests/s | measured, 3 repetitions |
| Corrected GPU 0.25 and 0.5, and GPU confirmation at 0.5 and 1.0 | measured, 3 repetitions; one R2 cell at 0.25 [partly on battery](results/20261226T050709Z-gpu-low-v3/NOTES.md) |
| Corrected CPU queue of 1 vs 64, and its confirmation | measured, 3 repetitions each; brief battery periods ([core](results/20261226T073145Z-cpu-core-v3/NOTES.md), [confirmation](results/20261226T074635Z-cpu-confirm-v3/NOTES.md)) |
| [Matched cross-check](results/20261226T055748Z-cross-check-matched/cross_check.json) | identical token counts; median TTFT within 4 ms and TPOT within 0.1 ms of `vllm bench serve` (24 requests, concurrency 1) |
| [Batching diagnosis](results/20261226T054705Z-batching-diagnosis/diagnosis.json) | FP16: 8 ms per token at concurrency 1, 191 ms at 2 and 4; FP32 did not fit in 4 GB |
| [int8 diagnosis](results/20261226T031358Z-int8-diagnosis/diagnosis.json) | run: the converted model itself diverges from FP32; root cause open |
| [Live vLLM drills](results/20261226T031930Z-live-checks/checks.json) and [Compose stack](results/20261226T033027Z-compose/check.txt) | passed after the gateway error-handling fix (run on battery: pass/fail only) |

- One laptop shared with a desktop session; load generator on the same host.
- Results at 1 request/s are sensitive to how many arrivals a 90 s window happens to draw.
- The cause of the batched-decode slowdown is not proven. A trace points to tensor-core matrix
  kernels on a card without tensor cores ([analysis](docs/FAILURE_ANALYSIS.md)).
- The gateway has no authentication, TLS or tenant fairness. Keep it on localhost.
- Text-only chat, streaming only, one model, one gateway process.

Model: Qwen2.5-0.5B-Instruct (Apache-2.0), revision `7ae557604adf67be50417f59c2c2f167def9a775`.
Weights are not included. This repository has no licence file, so no reuse rights are granted.
