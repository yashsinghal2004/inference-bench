# Benchmark report: 20261225T141859Z-cpu-confirm

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: CPU only (Intel64 Family 6 Model 141 Stepping 1, GenuineIntel); host: Windows-11-10.0.26300-SP0
- Image: `none (host Python)`
- Source hash `3c8d187b422c1444`, git `dea442c8de1d2c3d7e6dc957e3f7f839126b6b9a`
- SLO (plan `cpu-admission-and-int8-qwen0.5b` v2): TTFT ≤ 5.0s, TPOT ≤ 250ms, end-to-end ≤ 30.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## open-0.30 — short, open loop, 0.3 req/s for 120s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 | 3 | 103 | 55 | 48 | 0 | 0 | 40 | 0.11 [0.08–0.15] | 0.15 [0.14–0.17] | 10 [9–11] | 3443/6467/– | 85/98 | 8263/11994 | 2906/5859 |
| Q64 | 3 | 103 | 49 | 0 | 54 | 0 | 4 | 0.01 [0.01–0.02] | 0.12 [0.11–0.12] | 7 [7–8] | 20485/24155/– | 85/90 | 25542/29406 | 19968/23590 |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 81 ms, scheduling lag p95 22 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 83 ms, scheduling lag p95 21 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| q1__rep0 | 116 | – | – | – | – | – | 54 | 2520 | server 2254 |
| q1__rep1 | 122 | – | – | – | – | – | 55 | 2872 | server 2252 |
| q1__rep2 | 128 | – | – | – | – | – | 71 | 1748 | server 2254 |
| q64__rep0 | 137 | – | – | – | – | – | 59 | 2426 | server 2253 |
| q64__rep1 | 144 | – | – | – | – | – | 66 | 2675 | server 2254 |
| q64__rep2 | 144 | – | – | – | – | – | 69 | 1743 | server 2254 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| q1__rep0 | 8.7 | 61.0 → 61.0 |
| q64__rep0 | 10.6 | 72.0 → 72.0 |
| q1__rep1 | 6.9 | 72.0 → 72.0 |
| q64__rep1 | 6.7 | 60.0 → 57.0 |
| q1__rep2 | 7.5 | 73.0 → 73.0 |
| q64__rep2 | 10.4 | 113.0 → 113.0 |
