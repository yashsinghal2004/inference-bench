# Benchmark report: 20261224T101520Z-cpu-r0

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: CPU only (Intel64 Family 6 Model 141 Stepping 1, GenuineIntel); host: Windows-11-10.0.26300-SP0
- Image: `none (host Python)`
- Source hash `e4c5308b4ee778db`, git `not a repository`
- SLO (plan `cpu-reference-qwen0.5b` v1): TTFT ≤ 5.0s, TPOT ≤ 250ms, end-to-end ≤ 30.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 3 | 24 | 24 | 0 | 0 | 0 | 100 | 0.18 [0.17–0.19] | 0.18 [0.17–0.19] | 12 [11–12] | 516/591/– | 77/90 | 5414/6179 | 0/0 |

- R0: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 78 ms, scheduling lag p95 0 ms

## closed-c1-long — long, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 3 | 24 | 24 | 0 | 0 | 0 | 100 | 0.14 [0.14–0.15] | 0.14 [0.14–0.15] | 9 [9–10] | 1914/2131/– | 79/87 | 6898/7590 | 0/0 |

- R0: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 78 ms, scheduling lag p95 0 ms

## closed-c2-short — short, closed loop, concurrency 2

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 3 | 24 | 24 | 0 | 0 | 0 | 12 | 0.02 [0.02–0.02] | 0.19 [0.19–0.20] | 12 [12–13] | 5727/6093/– | 75/79 | 10422/10897 | 5203/5600 |

- R0: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 78 ms, scheduling lag p95 0 ms

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| R0 | 0 | 18/24 | 8/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| cpu__rep0 | 144 | – | – | – | – | – | 71 | 818 | server 2314 |
| cpu__rep1 | 141 | – | – | – | – | – | 70 | 2084 | server 2304 |
| cpu__rep2 | 131 | – | – | – | – | – | 65 | 2184 | server 2305 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| cpu__rep0 | 7.9 | 370.0 → 363.0 |
| cpu__rep1 | 10.0 | 353.0 → 353.0 |
| cpu__rep2 | 6.7 | 357.0 → 357.0 |
