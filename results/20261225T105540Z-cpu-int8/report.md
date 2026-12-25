# Benchmark report: 20261225T105540Z-cpu-int8

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: CPU only (Intel64 Family 6 Model 141 Stepping 1, GenuineIntel); host: Windows-11-10.0.26300-SP0
- Image: `none (host Python)`
- Source hash `3c8d187b422c1444`, git `dea442c8de1d2c3d7e6dc957e3f7f839126b6b9a`
- SLO (plan `cpu-admission-and-int8-qwen0.5b` v2): TTFT ≤ 5.0s, TPOT ≤ 250ms, end-to-end ≤ 30.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| FP32 | 3 | 24 | 24 | 0 | 0 | 0 | 100 | 0.17 [0.16–0.18] | 0.17 [0.16–0.18] | 11 [10–11] | 538/640/– | 84/92 | 5815/6448 | 0/0 |
| INT8 | 3 | 24 | 24 | 0 | 0 | 0 | 100 | 0.21 [0.20–0.23] | 0.21 [0.20–0.23] | 13 [13–14] | 225/276/– | 73/85 | 4824/5559 | 0/0 |

- FP32: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 81 ms, scheduling lag p95 0 ms
- INT8: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 66 ms, scheduling lag p95 0 ms

## closed-c1-long — long, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| FP32 | 3 | 24 | 24 | 0 | 0 | 0 | 100 | 0.13 [0.13–0.14] | 0.13 [0.13–0.14] | 9 [8–9] | 2066/2269/– | 85/90 | 7449/8171 | 0/0 |
| INT8 | 3 | 24 | 24 | 0 | 0 | 0 | 100 | 0.19 [0.17–0.20] | 0.19 [0.17–0.20] | 12 [11–13] | 807/924/– | 70/83 | 5230/6030 | 0/0 |

- FP32: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 81 ms, scheduling lag p95 0 ms
- INT8: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 68 ms, scheduling lag p95 0 ms

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| FP32 | 0 | 18/24 | 8/8 |
| INT8 | 0 | 0/24 | 0/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| fp32__rep0 | 103 | – | – | – | – | – | 82 | 3433 | server 2315 |
| fp32__rep1 | 107 | – | – | – | – | – | 87 | 3393 | server 2303 |
| fp32__rep2 | 106 | – | – | – | – | – | 82 | 2030 | server 2309 |
| int8__rep0 | 86 | – | – | – | – | – | 84 | 1072 | server 3298 |
| int8__rep1 | 76 | – | – | – | – | – | 81 | 2527 | server 3308 |
| int8__rep2 | 79 | – | – | – | – | – | 80 | 1587 | server 3303 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| int8__rep0 | 25.9 | 428.0 → 402.0 |
| fp32__rep0 | 10.0 | 389.0 → 396.0 |
| int8__rep1 | 14.7 | 389.0 → 389.0 |
| fp32__rep1 | 7.6 | 391.0 → 395.0 |
| fp32__rep2 | 7.4 | 391.0 → 399.0 |
| int8__rep2 | 14.5 | 389.0 → 389.0 |
