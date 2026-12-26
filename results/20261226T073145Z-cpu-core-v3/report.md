# Benchmark report: 20261226T073145Z-cpu-core-v3

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: CPU only (Intel64 Family 6 Model 141 Stepping 1, GenuineIntel); host: Windows-11-10.0.26300-SP0
- Image: `none (host Python)`
- Source hash `c7663de3d806b3f9`, git `943b928333573d98d6a0ccaa612aa8db98a91d70`
- SLO (plan `cpu-admission-and-int8-qwen0.5b` v3): TTFT ≤ 5.0s, TPOT ≤ 250ms, end-to-end ≤ 30.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## open-0.30 — short, open loop, 0.3 req/s for 120s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 | 3 | 109 | 69 | 40 | 0 | 0 | 55 | 0.16 [0.13–0.19] | 0.19 [0.18–0.20] | 12 [11–13] | 3168/5422/– | 70/79 | 7639/9991 | 2672/4938 |
| Q64 | 3 | 109 | 66 | 2 | 41 | 0 | 7 | 0.02 [0.01–0.02] | 0.15 [0.11–0.20] | 10 [7–13] | 12826/25219/– | 70/77 | 17807/29629 | 12312/24804 |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 70 ms, scheduling lag p95 22 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 70 ms, scheduling lag p95 19 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Per repetition

Compliant = completed within every latency target. A repetition is one sample; the
requests inside it are not independent repetitions.

| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |
|---|---|--:|--:|--:|--:|--:|
| open-0.30 | Q1 | 0 | 16 / 29 | 0.127 | 22 | 0 |
| open-0.30 | Q1 | 1 | 24 / 43 | 0.192 | 25 | 0 |
| open-0.30 | Q1 | 2 | 20 / 37 | 0.172 | 22 | 0 |
| open-0.30 | Q64 | 0 | 3 / 29 | 0.021 | 29 | 0 |
| open-0.30 | Q64 | 1 | 3 / 43 | 0.020 | 17 | 24 |
| open-0.30 | Q64 | 2 | 2 / 37 | 0.015 | 20 | 17 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| q1__rep0 | 125 | – | – | – | – | – | 56 | 2873 | server 2254 |
| q1__rep1 | 124 | – | – | – | – | – | 54 | 4257 | server 2256 |
| q1__rep2 | 119 | – | – | – | – | – | 52 | 4558 | server 2251 |
| q64__rep0 | 143 | – | – | – | – | – | 55 | 4070 | server 2253 |
| q64__rep1 | 146 | – | – | – | – | – | 60 | 3935 | server 2256 |
| q64__rep2 | 138 | – | – | – | – | – | 54 | 4652 | server 2256 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| q1__rep0 | 7.3 | 159.0 → 163.0 |
| q64__rep0 | 6.9 | 139.0 → 139.0 |
| q1__rep1 | 6.7 | 136.0 → 140.0 |
| q64__rep1 | 6.6 | 138.0 → 138.0 |
| q64__rep2 | 6.7 | 84.0 → 85.0 |
| q1__rep2 | 6.7 | 85.0 → 85.0 |
