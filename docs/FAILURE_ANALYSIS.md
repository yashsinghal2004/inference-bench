# Failure analysis

## 1. Batched decode collapses on this GPU (open)

**Symptom.** Time per output token ~10 ms with one running request, ~190–200 ms with two or four
(diagnosis run), rising to ~350 ms at 32 mixed requests (pilot). Total throughput at any tested
concurrency stayed below the single-request figure (pilot: 77 tok/s at 1, 56 tok/s at 32).

**Effect on the SLO.** TPOT ≤ 80 ms is missed by every request from concurrency 2 upward, so
goodput is zero there.

**Ruled out as the sole cause** (one change at a time, 1 repetition):

| hypothesis | test | batched TPOT |
|---|---|--:|
| torch.compile / CUDA graphs | `--enforce-eager` | unchanged, ~196 ms (and 5× slower at 1) |
| async scheduling | `--no-async-scheduling` | unchanged, ~197 ms |
| KV memory pressure | KV use was 1–4 % at concurrency 4 | not plausible |

**Observations.** At batch ≥ 2 the GPU reports ~98–100 % utilisation but ~25 W, against ~33 W at
batch 1. A Triton `kernel_unified_attention` JIT compile was logged during inference, which
explains at most a one-off spike, not a steady step time.

**Later test (3 repetitions of the core comparison, 1 of this variant).** vLLM's native Qwen2
implementation (`--model-impl vllm`) still took ~193 ms per token at concurrency 2 and ~191 ms at
4, so the Transformers modeling backend is **not** the cause.

**GPU profiler trace** ([kernels](../results/20261225T132612Z-live-checks/gpu_kernels.json),
16 output tokens, one run). With one request, the largest kernel time is matrix-vector
(`gemv2T`, 548 ms). With two, it is matrix-matrix kernels named for tensor cores
(`volta_..._s884gemm`: 2226 ms and 1025 ms), about 190 ms per step, which matches the slowdown.
The Triton attention kernel takes about 5 ms in both, so it is **not** the cause.

**Leading hypothesis, not proven.** The GTX 1650
[has no tensor cores](https://www.tomshardware.com/reviews/geforce-gtx-1650-turing-gpu,6096.html),
so FP16 matrix-matrix multiplication through those kernels is slow on it. **Test:** compare one
and two concurrent requests with `--dtype float32`.

**That test was attempted and could not run** ([record](../results/20261226T054705Z-batching-diagnosis/diagnosis.json)). At the same memory setting
(`--gpu-memory-utilization 0.75`) FP32 left no room for the KV cache, so vLLM refused to start.
The FP16 half reproduced the slowdown on mains power: median TPOT 8.1 ms at concurrency 1, 190.6 ms
at 2 and 191.3 ms at 4, with mean GPU clocks no lower in the batched cells, so clock throttling does
not explain it. The hypothesis stays unproven.

**Mitigation measured.** One running request at a time; see [decisions](DECISIONS.md).

### Client measurements agree on matched input

[Matched cross-check](../results/20261226T055748Z-cross-check-matched/cross_check.json): the same 24 rendered prompts, forced 64 output tokens, concurrency 1,
alternating clients, on mains. Token counts were identical. Median TTFT was 304 and 305 ms for this
harness against 301 and 302 ms for `vllm bench serve`; median TPOT was 8.2 to 8.3 ms for both. This
covers concurrency 1 only.

### Single-request speed also varies on this laptop

On one server, median TPOT at concurrency 1 was 12.8 ms, then 49.6 ms a few minutes later
([cross-check](../results/20261225T134119Z-cross-check/cross_check.json)). The laptop was found to
be on battery straight afterwards; that this is the cause is **not verified**, and the power state
of earlier runs was not recorded. Both values meet the 80 ms target, but any figure that depends
on 8 ms decoding may not reproduce. Record mains power before benchmarking.

## 0. The confirmation runs were not independent (fixed, partly re-measured)

**Defect.** Arrival seeds were `suite seed + repetition`: seeds [1,2,3] for the original runs and
[2,3,4] for the "second seed" runs. Prompts differed, but two of three arrival schedules were
bit-identical at 0.5 and 1.0 requests/s on GPU and 0.30 on CPU
([audit](../results/audit-2026-12-25/schedule_audit_historical.json)). The documents claimed the
results had been confirmed on new arrivals. They had not.

**Effect.** On new schedules at 1.0 requests/s the one-request cap still beats stock vLLM, but by
much less ([comparison](CORRECTED_RESULTS.md)). Repetitions that drew 70-74 arrivals in 90 s did
far better than those that drew 85-90, and the old average rested on two light draws. That does
not explain all of the drop: at 90 arrivals the new repetitions are also below the old ones, and
the cause of that difference is not identified.

**Lesson.** Three 90-second windows near capacity are a small sample. Report every repetition.

## 2. Defects found and fixed during development

| defect | found by | fix / guard |
|---|---|---|
| `TransformersEngine` had no `open()`: R0 would fail on its first request | mypy | method added; engine tests including greedy parity with `generate` |
| CPU report listed the host GPU as if it had been used | reading the report | `compute_device()`; regression test |
| Real pilot runs would be watermarked "SIMULATED" | code review | `run_banner()`; regression test |
| Saved artifacts contained the user's home path | pre-publish scan | `redact_tree()` after each run; regression test |
| Memory guard hard-coded 4096 MiB and ignored RAM | code review | `require_memory()`; regression test |
| Memory guard read Windows free RAM for containers, skipping servers the Docker VM had room for | a skipped vLLM group | checks memory inside the VM; affected runs marked superseded |
| `ib serve` loaded no latency target, so the goodput metric stayed 0 | live Prometheus check | `slo` block in serving configs; test |
| Gateway image lacked `transformers` and `jinja2`: the Compose gateway could not start or template | running the image | `requirements/gateway.txt`; CI imports them |
| Gateway image listened only on container loopback by default | running the image | `--host`; default command binds all interfaces |
| Latency clock ticked every 15.6 ms on Windows | stepped TTFT values in results | `perf_counter`; test. GPU runs keep the coarse timer |
| Drill recovery check raced the gateway's cleanup after `[DONE]`; all 5 drills failed on Linux | first CI run | wait for the drain again; CI runs the drills |

| Arrival schedules reused between confirmation and original runs | external audit, reproduced from records | versioned seed scheme, `ib schedule-audit` in CI, regression tests |
| A completed record with no token count passed the latency target | code review | metric version 2; 0 saved records affected |
| An unexpected engine error mid-stream was recorded as `cancelled`, with no error event | code review, reproduced by test | explicit `internal_error` event and outcome |
| An unexpected error while opening a stream was never counted | code review, reproduced by test | counted `internal_error`, permit released |

The first four did not change any measured number.
The timer limits GPU TTFT to 15.6 ms steps; the reported gaps are far larger, except gateway
overhead, which is below it. Reports were regenerated from unchanged
records.

## 3. Operational limits observed

- Two background runs were stopped for critically low host memory (a download and a diagnosis
  run). The partial diagnosis run is kept and labelled PARTIAL.
- With a 30 s server deadline, the gateway cut off all 64 requests of the pilot's 32-concurrency
  cell that vLLM alone finished in up to ~46 s. That is the deadline working as configured, and
  it shows why goodput must be read with timeouts.

## Where the headline could be wrong (counterexample search)

Checked: goodput for R1 and R3 (1.0 and 2.0 requests/s) and for Q1 and Q64 (0.30) was recomputed
from the raw records with separate code, and matched per repetition.

- **The counterexample:** at 2.0 requests/s R3 is no better in any useful sense (2 % of requests
  met the SLO) and it timed out 12 % of them, while R1 finished all, very late.
- R1 had a 60 s client timeout, R2 and R3 a 30 s server deadline, so their failure counts are
  not like for like. Goodput is, because nothing that slow counts as good.
- R3's repetitions at 1.0 range from 0.38 to 0.56: wide, though far from R1.
- The gain exists only because batching is broken here. Where batching works, a cap of one would
  lower capacity.
- One GPU, one model, one vLLM version, one workload seed (the runs on a second prompt set reused arrival schedules; see section 0).

## Dynamic int8 scored 0/24

[Diagnosis record](../results/20261226T031358Z-int8-diagnosis/diagnosis.json): same prompts, one per call, no padding, evaluation mode.

| variant | quality | first-token logit cosine to FP32 (6 prompts) | same top token |
|---|--:|--:|--:|
| FP32 | 18/24 | 1.00 | 6/6 |
| int8, all linear layers (169) | 0/24 | 0.21 to 0.56 | 0/6 |
| int8, `lm_head` kept in FP32 (168) | 0/24 | 0.24 to 0.57 | 0/6 |

The error is in the converted model's forward pass, before decoding, and `lm_head` alone does not
explain it. Sampled answers reply to the system prompt and ignore the question. A problem in the
oneDNN dynamic-quantization kernels on this CPU is a **hypothesis, not tested** (no other engine or
layer subset was compared). int8 stays rejected.
