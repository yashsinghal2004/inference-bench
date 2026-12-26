# Benchmark methodology

## Predeclaration

Targets, limits and the selection rule are in [`plans/plan-v1.yaml`](../plans/plan-v1.yaml),
written before any model was run. A revision gets a new file; old plans and pilot runs are kept.
Corrected runs use [`plan-v3`](../plans/plan-v3.yaml) and
[`plan-cpu-v3`](../plans/plan-cpu-v3.yaml): same SLO, rates, durations, prompts and rule.

## Independence of arrival schedules

Policies compared **within** an experiment get identical prompts at identical times. Experiments
or repetitions claimed to be **independent** must not share a schedule.

Suites without `seed_scheme` (all runs before plan v3) seeded arrivals with `suite seed +
repetition`, so suites with seeds 1 and 2 shared two of three schedules. Suites with
`sha256-cell-v1` declare one base seed per repetition (GPU 1001-1003, GPU confirmation
2001-2003, CPU 3001-3003, CPU confirmation 4001-4003) and derive separate arrival, prompt-order
and execution-order streams with SHA-256 from the seed and the cell's load definition.

`ib schedule-audit <suites>` checks planned schedules without a model (also in CI);
`ib schedule-audit --records <runs>` checks the offsets saved runs actually used. Reports of
versioned runs refuse missing, altered or unpaired records.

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
| metric version 2 | additionally, a record with no token count, a missing time or events out of order is not good (version 1 let a missing count pass TPOT) |
| goodput | good requests / (first scheduled arrival → last outcome, drain included) |
| good % | good / **offered** (rejections, failures and drops stay in the denominator) |
| percentiles | linear interpolation; P95 needs ≥ 20 samples, P99 ≥ 100, else omitted |

TTFT and end-to-end start at actual submission, not at the planned arrival; scheduling lag is
reported beside them. On the saved records, timing from the planned arrival changes 2 of 1518
compliant requests ([audit](../results/audit-2026-12-25/measurement_audit.md)).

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
- v3 suites refuse to measure on battery, and record GPU clocks, power and mains state.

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

## Commit ids in older records

The public history was rewritten once to drop private working notes, which changed commit ids. Run
manifests record the original ids; code is otherwise the same:

| id in records | id in this history |
|---|---|
| `274b615` | `9216f95` |
| `21515af` | `4130478` |
| `dea442c` | `bd02623` |
| `999da10` | `a474bdc` |
| `943b928` | `32c58fd` |
