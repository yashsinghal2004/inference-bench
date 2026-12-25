# Benchmark report: 20261224T104147Z-gpu-diagnose

> **PARTIAL RUN — interrupted before every planned cell completed.**

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `cc10e61d75103bc5`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v1): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| default | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 1.06 [1.06–1.06] | 1.06 [1.06–1.06] | 68 [68–68] | 313/–/– | 10/– | 938/– | –/– |
| eager | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 0.29 [0.29–0.29] | 0.29 [0.29–0.29] | 18 [18–18] | 398/–/– | 48/– | 3469/– | –/– |
| syncsched | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 0.89 [0.89–0.89] | 0.89 [0.89–0.89] | 57 [57–57] | 328/–/– | 12/– | 1102/– | –/– |

- default: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 – ms
- eager: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 47 ms, scheduling lag p95 – ms
- syncsched: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 16 ms, scheduling lag p95 – ms

## closed-c2-short — short, closed loop, concurrency 2

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| default | 1 | 8 | 8 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.16 [0.16–0.16] | 10 [10–10] | 625/–/– | 194/– | 12796/– | –/– |
| eager | 1 | 8 | 8 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.15 [0.15–0.15] | 10 [10–10] | 719/–/– | 197/– | 13047/– | –/– |
| syncsched | 1 | 8 | 8 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.15 [0.15–0.15] | 10 [10–10] | 742/–/– | 198/– | 13094/– | –/– |

- default: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms
- eager: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms
- syncsched: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 – ms

## closed-c4-short — short, closed loop, concurrency 4

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| default | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.29 [0.29–0.29] | 19 [19–19] | 1500/–/– | 191/– | 13570/– | –/– |
| eager | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.29 [0.29–0.29] | 18 [18–18] | 1485/–/– | 196/– | 13859/– | –/– |
| syncsched | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.29 [0.29–0.29] | 18 [18–18] | 1484/–/– | 196/– | 13906/– | –/– |

- default: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms
- eager: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 – ms
- syncsched: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 – ms

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| default__rep0 | 79 | 98 | 2318 | 1.4 | 4 | 0 | 43 | 842 | – |
| eager__rep0 | 88 | 81 | 2285 | 1.2 | 4 | 0 | 38 | 1638 | – |
| syncsched__rep0 | 57 | 92 | 2299 | 1.4 | 4 | 0 | 44 | 1340 | – |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| syncsched__rep0 | 153.3 | 352.0 → 2271.0 |
| default__rep0 | 147.1 | 340.0 → 2270.0 |
| eager__rep0 | 111.6 | 349.0 → 2261.0 |
