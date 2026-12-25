# Benchmark methodology

## Predeclaration

Targets, limits and the selection rule are in [`plans/plan-v1.yaml`](../plans/plan-v1.yaml),
written before any model was run. A revision gets a new file; old plans and pilot runs are kept.

## Metric definitions

All times come from one monotonic clock in the load generator (`perf_counter`). Runs made before
2026-12-25 13:40 local, including all GPU runs, used `time.monotonic`, which ticks every 15.6 ms
on Windows.

| metric | definition |
|---|---|
| TTFT | request submission → first non-empty content (role-only deltas and headers do not count) |
| TPOT | (last content − first content) / (output tokens − 1); undefined for < 2 tokens |
| inter-chunk latency | gap between content events; an event may hold several tokens |
| end-to-end | submission → stream end |
| queue wait | gateway admission wait (`x-queue-wait-ms`); not available on direct paths |
| good | completed **and** TTFT, TPOT, end-to-end all within the plan's targets |
| goodput | good requests / (first scheduled arrival → last outcome, drain included) |
| good % | good / **offered** (rejections, failures and drops stay in the denominator) |
| percentiles | linear interpolation; P95 needs ≥ 20 samples, P99 ≥ 100, else omitted |

Latency percentiles cover completed requests only, so always read them beside good % and the
rejection count: a server can improve its percentiles by refusing work.

## Load

- **Closed loop:** *c* workers, a fixed number of requests. Shows capacity at a concurrency.
- **Open loop:** seeded Poisson arrivals for a fixed duration, the same timetable for every
  target in a repetition. Scheduling lag is recorded; more than 256 outstanding requests are
  recorded as `dropped` (a client limit, not server saturation).

## Controls

- Same model revision, dtype (verified from logs), chat template, sampling and output budget.
- Forced output length (`ignore_eos`) for throughput; a separate greedy quality suite with normal
  stopping for quality.
- `/reset_prefix_cache` before every cell, so no cell inherits another's cached blocks.
- Warm-up requests are not recorded. Cold start is reported separately.
- Target order is shuffled per repetition with a fixed seed.
- Failed server groups and failed requests are kept and reported.

## Comparisons that are fair, and ones that are not

- R1 vs R2/R3 share one engine process: differences are the gateway path and its policy.
- R0 vs R1 share GPU, container, torch and weights, but R0 has **no batching** and uses the
  Transformers sampler. That difference is architectural, not a like-for-like kernel comparison.
- R0 is served through the same HTTP gateway code with one permit, so its numbers include that
  small overhead.
- CPU results are never compared with GPU results to claim an engine speed-up.

## Limits of this setup

A laptop GPU with power and thermal management, a desktop session sharing the GPU, and the load
generator on the same machine. Docker Desktop port forwarding sits on every client path. Cells
are small and short; treat tails with caution.

## Memory guard

Before starting a server the runner checks free VRAM, free host RAM and, for containers, free
memory inside the Docker VM. A refused server is recorded as a failed group, not dropped.
