# Benchmark report: 20261225T080639Z-cpu-admission

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: CPU only (Intel64 Family 6 Model 141 Stepping 1, GenuineIntel); host: Windows-11-10.0.26300-SP0
- Image: `none (host Python)`
- Source hash `2c355deb76409889`, git `not a repository`
- SLO (plan `cpu-admission-and-int8-qwen0.5b` v2): TTFT ≤ 5.0s, TPOT ≤ 250ms, end-to-end ≤ 30.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## open-0.08 — short, open loop, 0.08 req/s for 120s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 | 3 | 27 | 24 | 3 | 0 | 0 | 89 | 0.09 [0.06–0.11] | 0.09 [0.06–0.11] | 5 [4–7] | 484/4430/– | 72/78 | 5120/9008 | 0/3933 |
| Q64 | 3 | 27 | 27 | 0 | 0 | 0 | 89 | 0.09 [0.06–0.12] | 0.10 [0.07–0.13] | 6 [5–8] | 503/9025/– | 72/76 | 5257/13631 | 0/8514 |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 71 ms, scheduling lag p95 22 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 72 ms, scheduling lag p95 20 ms

## open-0.15 — short, open loop, 0.15 req/s for 120s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 | 3 | 50 | 44 | 6 | 0 | 0 | 78 | 0.12 [0.11–0.13] | 0.14 [0.13–0.14] | 9 [8–9] | 1013/5279/– | 74/85 | 5938/10232 | 461/4726 |
| Q64 | 3 | 50 | 50 | 0 | 0 | 0 | 72 | 0.11 [0.10–0.12] | 0.15 [0.15–0.16] | 10 [9–10] | 2998/9533/– | 72/77 | 7557/14020 | 2460/9010 |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 74 ms, scheduling lag p95 20 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 72 ms, scheduling lag p95 20 ms

## open-0.30 — short, open loop, 0.3 req/s for 120s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 | 3 | 107 | 59 | 48 | 0 | 0 | 46 | 0.14 [0.12–0.17] | 0.17 [0.16–0.18] | 11 [10–11] | 3044/5562/– | 72/84 | 7603/10375 | 2578/5017 |
| Q64 | 3 | 107 | 57 | 1 | 49 | 0 | 7 | 0.02 [0.01–0.02] | 0.14 [0.12–0.15] | 9 [8–10] | 16874/24624/– | 72/85 | 21464/29456 | 16094/24085 |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 72 ms, scheduling lag p95 21 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 73 ms, scheduling lag p95 17 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| q1__rep0 | 359 | – | – | – | – | – | 48 | 1363 | server 2249 |
| q1__rep1 | 344 | – | – | – | – | – | 35 | 3206 | server 2254 |
| q1__rep2 | 317 | – | – | – | – | – | 46 | 3568 | server 2255 |
| q64__rep0 | 374 | – | – | – | – | – | 51 | 1884 | server 2248 |
| q64__rep1 | 370 | – | – | – | – | – | 41 | 3349 | server 2254 |
| q64__rep2 | 338 | – | – | – | – | – | 51 | 3964 | server 2255 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| q1__rep0 | 8.0 | 365.0 → 365.0 |
| q64__rep0 | 10.2 | 391.0 → 391.0 |
| q1__rep1 | 6.9 | 369.0 → 369.0 |
| q64__rep1 | 6.8 | 372.0 → 372.0 |
| q64__rep2 | 6.9 | 421.0 → 421.0 |
| q1__rep2 | 6.8 | 421.0 → 421.0 |
