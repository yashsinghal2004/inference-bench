# inference-bench

**Question.** How many requests per second can one 4 GB laptop GPU complete within a latency
budget, and does limiting how many requests run at once improve that?

**Finding (GTX 1650, vLLM 0.35.0, Qwen2.5-0.5B).** With two or more requests in a batch, this card
takes roughly 200 ms per output token instead of about 8 ms. Admitting **one request at a time**
in the gateway (R3) beats stock vLLM (R1) at 1 request/s, but **by much less on independent
arrival schedules than first published**, and it **fails the overload gate**: at 2 requests/s it
does not complete enough requests to pass.

*Goodput* (shown as "req/s") means requests per second that finished **and** met every target:
first token within 1 s, at most 80 ms per further token, whole answer within 8 s.

<!-- results:start -->

### 1.0 requests/s offered

| run | R1 compliant / offered | R3 compliant / offered | R1 req/s | R3 req/s [min-max] | R3 per repetition | R3 timeouts | gates |
|---|--:|--:|--:|--:|---|--:|---|
| old, seeds 1-3 | 4 / 234 | 129 / 234 | 0.013 | 0.485 [0.38-0.56] | 34/90, 44/70, 51/74 | 0 | pass |
| old confirm, seeds 2-4 (overlaps) | 2 / 234 | 109 / 234 | 0.007 | 0.409 [0.30-0.49] | 38/70, 44/74, 27/90 | 0 | pass |
| new | 0 / 265 | 52 / 265 | 0.000 | 0.192 [0.12-0.30] | 27/85, 14/90, 11/90 | 0 | pass |
| new confirm (disjoint) | pending | pending | | | | | |

### 2.0 requests/s offered

| run | R1 compliant / offered | R3 compliant / offered | R1 req/s | R3 req/s [min-max] | R3 per repetition | R3 timeouts | gates |
|---|--:|--:|--:|--:|---|--:|---|
| old, seeds 1-3 | 2 / 324 | 7 / 324 | 0.009 | 0.027 [0.02-0.03] | 3/121, 2/104, 2/99 | 39 | FAIL: 12% not completed (limit 1%) |
| old confirm, seeds 2-4 (overlaps) | pending | pending | | | | | |
| new | 2 / 343 | 5 / 343 | 0.009 | 0.019 [0.00-0.03] | 3/112, 0/103, 2/128 | 69 | FAIL: 20% not completed (limit 1%); FAIL: ranges overlap |
| new confirm (disjoint) | pending | pending | | | | | |

Not yet run: cpu-confirm-v3, cpu-core-v3, gpu-confirm-v3, gpu-low-v3.

<!-- results:end -->

**Correction.** The earlier "second seed" confirmation is not independent: two of its three
arrival schedules were identical to schedules in the run it confirmed, because arrivals were
seeded with `suite seed + repetition`. The old records are unchanged and still reproduce their
own numbers; they are labelled legacy. See the
[schedule audit](results/audit-2026-12-25/schedule_audit_historical.json),
[all comparisons](docs/CORRECTED_RESULTS.md) and the
[independent recomputation](results/audit-2026-12-25/measurement_audit.md).

**What this repository adds:** the streaming gateway (admission control, bounded queue,
deadlines, cancellation, metrics), the load generator, schedule and pairing checks, reports
rebuilt from per-request records, and failure drills. **What it does not:** batching, the KV
cache and prefix caching are vLLM's.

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

## Legacy measurements (first schedules)

Valid as records of what ran; do not read them as confirmed. Arrival schedules were seeds 1–3.

- [GPU core comparison](results/20261225T061623Z-gpu-core/report.md)
  ([chart](docs/img/gpu_goodput_vs_load.png), [TTFT](docs/img/gpu_ttft_vs_load.png)): at 0.25 and
  0.5 requests/s R3 was ahead of R1; corrected runs at those loads are listed above as pending
  until they exist.
- [CPU queue of 1 vs 64](results/20261225T080639Z-cpu-admission/report.md)
  ([chart](docs/img/cpu_admission_goodput.png)), 0.30 requests/s.

| other experiment | result |
|---|---|
| Gateway overhead (R2 vs R1) | not detectable in either run |
| Prefix caching off → on (**a vLLM feature**, on by default), repeated 512-token prompts | TTFT p50 1188 → 172 ms; no change on unique prompts ([report](results/20261225T073509Z-gpu-prefix/report.md)) |
| `--model-impl vllm` | does **not** fix batched decode ([report](results/20261225T061217Z-gpu-native/report.md)) |
| Token budget (700) vs one-at-a-time, mixed lengths | 0.58 vs 0.77 completed requests/s |
| 4-bit `bitsandbytes` | **not supported** by this vLLM version; server refused to start |
| Dynamic int8 on CPU | faster first token, **0/24** quality against 18/24, so rejected ([report](results/20261225T105540Z-cpu-int8/report.md)); cause not yet diagnosed |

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
[Runbook](docs/RUNBOOK.md) · [Status](STATUS.md) · [Learning notes](LEARNING.md)

## Status and limitations

| area | state |
|---|---|
| Gateway, measurement and schedule checks | 115 automated tests; fixture failure drills |
| Corrected GPU comparison, 1.0 and 2.0 requests/s | measured, 3 repetitions |
| Corrected GPU 0.25 and 0.5, GPU confirmation, CPU queue runs | **pending**: `scripts\run_v3.ps1` |
| Diagnostics: matched cross-check, batching at FP16/FP32, int8 | **pending**: same script, not yet run |
| [Live vLLM drills](results/20261225T132612Z-live-checks/checks.json) and [Compose stack](results/20261225T134809Z-compose/check.txt) | passed, run before the gateway error-handling fix |

- One laptop shared with a desktop session; load generator on the same host.
- Results at 1 request/s are sensitive to how many arrivals a 90 s window happens to draw.
- The cause of the batched-decode slowdown is not proven. A trace points to tensor-core matrix
  kernels on a card without tensor cores ([analysis](docs/FAILURE_ANALYSIS.md)).
- The earlier cross-check used different prompts for each client, so it shows no parity.
- The gateway has no authentication, TLS or tenant fairness. Keep it on localhost.
- Text-only chat, streaming only, one model, one gateway process.

Model: Qwen2.5-0.5B-Instruct (Apache-2.0), revision `7ae557604adf67be50417f59c2c2f167def9a775`.
Weights are not included. This repository has no licence file, so no reuse rights are granted.
