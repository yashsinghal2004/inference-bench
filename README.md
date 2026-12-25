# inference-bench

Find the fastest **reliable** serving configuration for one small open-weight model on one
machine: a streaming gateway with admission control, a benchmark harness that rebuilds every
table from per-request records, and failure drills.

**Question.** How many requests per second can this laptop complete within a latency budget, and
which change improves that without breaking output quality?

**One verified finding.** On a GTX 1650 4 GB, vLLM 0.35.0 takes about 8 ms per output token with
one request running and about 200 ms with two or more. Admitting **one request at a time** in the
gateway (R3) raised goodput at 1 request/s from 0.01 to 0.49 requests/s, with output quality
unchanged (17/24). Three repetitions.
Proof: [report](results/20261225T061623Z-gpu-core/report.md) and its `cells/*.jsonl`.

**One important limitation.** The rule declared before the runs judges the highest load
(2 requests/s), and **R3 does not pass it**: everything is overloaded there, and R3 timed out on
12 % of requests against a 1 % limit. The gain holds at 0.25–1.0 requests/s. It is specific to
this GPU, where batching is broken for a reason **not yet identified**.

![goodput vs offered load](docs/img/gpu_goodput_vs_load.png)

R1 (stock vLLM, orange) is hidden under R2 (same engine behind the gateway, green).

## Results

SLO (a target chosen for this project): TTFT ≤ 1 s, TPOT ≤ 80 ms, end-to-end ≤ 8 s.

**GPU, open-loop load, 128 prompt / 64 output tokens.** Goodput in requests/s (share of offered
requests that met the SLO):

| offered load | R1 stock vLLM | R2 via gateway | R3 one at a time |
|--:|--:|--:|--:|
| 0.25 | 0.07 (30 %) | 0.06 (28 %) | **0.20 (82 %)** |
| 0.5 | 0.04 (9 %) | 0.04 (9 %) | **0.34 (71 %)** |
| 1.0 | 0.01 (2 %) | 0.01 (2 %) | **0.49 (55 %)** |
| 2.0 | 0.01 (1 %) | 0.01 (1 %) | 0.03 (2 %) |

The price of R3: requests wait in the queue instead of slowing each other down. At 2 requests/s
its TTFT is far worse than R1's ([chart](docs/img/gpu_ttft_vs_load.png)).

**CPU, the gateway's own bounded queue** (Transformers, SLO TTFT ≤ 5 s;
[report](results/20261225T080639Z-cpu-admission/report.md)). At 0.30 requests/s a queue of 1
gave 0.14 good requests/s [0.12–0.17] against 0.02 [0.01–0.02] for a queue of 64. It does this by
rejecting 45 % of requests quickly instead of timing out 46 % of them slowly.

![CPU admission](docs/img/cpu_admission_goodput.png)

**Other experiments**

| experiment | result |
|---|---|
| Gateway overhead (R2 vs R1) | not detectable (timer step 15.6 ms) |
| Prefix caching off → on, repeated 512-token prompts, concurrency 1 | TTFT p50 1188 → 172 ms; no change on unique prompts ([report](results/20261225T073509Z-gpu-prefix/report.md)). vLLM's feature, on by default |
| `--model-impl vllm` | does **not** fix batched decode ([report](results/20261225T061217Z-gpu-native/report.md)) |
| Token budget (700) vs one-at-a-time, mixed lengths | 0.58 vs 0.77 completed requests/s: the budget still lets requests batch |
| 4-bit `bitsandbytes` | **not supported** by this vLLM version; server refused to start |
| Output quality, 24 greedy tasks | 18/24 Transformers, 17/24 vLLM (all paths) |

CPU and GPU numbers are not an engine comparison.

**int8 on CPU: faster, and unusable.** Dynamic int8 cut median TTFT from 538 to 225 ms (128-token
prompts) and from 2066 to 807 ms (512-token prompts), concurrency 1, 3 repetitions
([report](results/20261225T105540Z-cpu-int8/report.md)). It scored **0/24** on the quality tasks
against 18/24 for FP32, with answers unrelated to the question, so the predeclared rule rejects
it. The latency-only goodput figure does not see this. The cause has not been diagnosed.

**Repeated on a second workload seed: both results hold** (3 repetitions, on mains power).

| run | first seed | second seed |
|---|---|---|
| [GPU, 0.5 req/s](results/20261225T135242Z-gpu-confirm/report.md): capped vs stock | 0.34 vs 0.04 | 0.36 [0.32–0.39] vs 0.03 [0.00–0.05] |
| GPU, 1.0 req/s: capped vs stock | 0.49 vs 0.01 | 0.41 [0.30–0.49] vs 0.01 [0.00–0.01] |
| [CPU, 0.30 req/s](results/20261225T141859Z-cpu-confirm/report.md): queue 1 vs 64 | 0.14 vs 0.02 | 0.11 [0.08–0.15] vs 0.01 [0.01–0.02] |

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

## Quick demonstration (no model, about a minute)

```powershell
.\.venv\Scripts\ib.exe smoke          # streaming, cancellation, no leaked capacity
.\.venv\Scripts\ib.exe failure-drill  # unavailable, slow, mid-stream failure, disconnect, overload
```

Both use the **simulated** fixture backend and say so.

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
powershell -ExecutionPolicy Bypass -File scripts\run_remaining.ps1 # pending checks (not yet run)
.\.venv\Scripts\ib.exe report results\<run>                       # rebuild tables and charts
.\.venv\Scripts\ib.exe down                                       # remove this project's container
```

The serving stack (`docker compose up`) is in [docs/RUNBOOK.md](docs/RUNBOOK.md). The gateway image
is tested on its own; the full three-service stack has not been run.

## Under five minutes: reviewer checklist

1. `ib smoke` and `ib failure-drill` pass.
2. `pytest tests/unit/test_metrics.py`: hand-calculated goodput and denominators.
3. `ib report results/20261225T061623Z-gpu-core` regenerates the headline table from records.
4. `src/inference_bench/admission.py`: the policy, fairness rule and cancel/grant race.
5. `docs/FAILURE_ANALYSIS.md`: what the headline does *not* establish.

## Documentation

[Hardware](docs/HARDWARE.md) · [Methodology](docs/METHODOLOGY.md) · [API](docs/API.md) ·
[Decisions](docs/DECISIONS.md) · [Failure analysis](docs/FAILURE_ANALYSIS.md) ·
[Runbook](docs/RUNBOOK.md) · [Status](STATUS.md) · [Learning notes](LEARNING.md)

## Status and limitations

| area | state |
|---|---|
| Gateway, admission, cancellation, metrics | 94 automated tests; 5 failure drills on the simulated backend |
| GPU core comparison, prefix caching, CPU admission | measured, 3 repetitions |
| CPU int8 quantization | measured, 3 repetitions; rejected on quality |
| Second-seed repeats | measured, 3 repetitions; both results hold |
| [Live vLLM drills](results/20261225T132612Z-live-checks/checks.json): saturation, disconnect, paused and killed backend | 4 of 4 passed |
| [`vllm bench serve` cross-check](results/20261225T134119Z-cross-check/cross_check.json) | median TPOT agrees (49.6 ms); TTFT does not (635 vs 191–335 ms, different prompts) |
| GPU profiler trace | collected, one run |
| CI (lint, types, tests, fixture drills on Python 3.11 and 3.12; gateway image) | passing |
| [Full Compose stack](results/20261225T134809Z-compose/check.txt) | started, streamed, both Prometheus targets up |

- One laptop, shared with a desktop session; load generator on the same host.
- GPU timings were taken with a 15.6 ms Windows timer (fixed for later runs).
- The cause of the batched-decode collapse is not proven. A profiler trace points to tensor-core
  matrix kernels on a GPU without tensor cores ([analysis](docs/FAILURE_ANALYSIS.md)).
- Single-request decode speed varied between about 13 and 50 ms per token in one later session,
  so the GPU figures may not reproduce exactly. Power state was not recorded for them.
- The gateway has no authentication, TLS or tenant fairness. Keep it on localhost.
- Text-only chat, streaming only, one model, one gateway process (limits are per process).

Model: Qwen2.5-0.5B-Instruct (Apache-2.0), revision `7ae557604adf67be50417f59c2c2f167def9a775`.
Weights are not included. This repository has no licence file, so no reuse rights are granted.
