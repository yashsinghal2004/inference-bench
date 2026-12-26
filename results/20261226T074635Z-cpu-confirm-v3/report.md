# Benchmark report: 20261226T074635Z-cpu-confirm-v3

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
| Q1 | 3 | 101 | 61 | 40 | 0 | 0 | 52 | 0.15 [0.11–0.17] | 0.17 [0.16–0.17] | 11 [10–11] | 3216/5323/– | 70/85 | 7580/10676 | 2796/4906 |
| Q64 | 3 | 101 | 61 | 0 | 40 | 0 | 10 | 0.02 [0.01–0.04] | 0.15 [0.13–0.17] | 9 [8–11] | 16236/24388/– | 71/95 | 20725/29589 | 15781/23844 |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 71 ms, scheduling lag p95 21 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 71 ms, scheduling lag p95 19 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Per repetition

Compliant = completed within every latency target. A repetition is one sample; the
requests inside it are not independent repetitions.

| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |
|---|---|--:|--:|--:|--:|--:|
| open-0.30 | Q1 | 0 | 19 / 30 | 0.164 | 20 | 0 |
| open-0.30 | Q1 | 1 | 20 / 33 | 0.165 | 21 | 0 |
| open-0.30 | Q1 | 2 | 14 / 38 | 0.114 | 20 | 0 |
| open-0.30 | Q64 | 0 | 5 / 30 | 0.036 | 24 | 6 |
| open-0.30 | Q64 | 1 | 2 / 33 | 0.015 | 18 | 15 |
| open-0.30 | Q64 | 2 | 3 / 38 | 0.021 | 19 | 19 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| q1__rep0 | 122 | – | – | – | – | – | 47 | 4462 | server 2251 |
| q1__rep1 | 124 | – | – | – | – | – | 49 | 4680 | server 2254 |
| q1__rep2 | 120 | – | – | – | – | – | 59 | 3430 | server 2251 |
| q64__rep0 | 144 | – | – | – | – | – | 54 | 4498 | server 2255 |
| q64__rep1 | 140 | – | – | – | – | – | 54 | 4461 | server 2252 |
| q64__rep2 | 141 | – | – | – | – | – | 67 | 3095 | server 2256 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| q1__rep0 | 6.7 | 85.0 → 94.0 |
| q64__rep0 | 6.7 | 94.0 → 99.0 |
| q1__rep1 | 6.6 | 83.0 → 93.0 |
| q64__rep1 | 6.6 | 95.0 → 95.0 |
| q1__rep2 | 6.7 | 95.0 → 95.0 |
| q64__rep2 | 7.0 | 176.0 → 176.0 |
