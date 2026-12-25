# Benchmark report: 20261225T110840Z-cpu-confirm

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
| Q1 | 3 | 103 | 54 | 49 | 0 | 0 | 34 | 0.10 [0.09–0.10] | 0.15 [0.14–0.16] | 10 [9–10] | 3975/7046/– | 85/120 | 9834/14071 | 3406/6429 |
| Q64 | 1 | 33 | 16 | 1 | 16 | 0 | 6 | 0.02 [0.02–0.02] | 0.12 [0.12–0.12] | 8 [8–8] | 11532/–/– | 78/– | 16922/– | 11015/– |

- Q1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 81 ms, scheduling lag p95 20 ms
- Q64: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 76 ms, scheduling lag p95 14 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| q1__rep0 | 116 | – | – | – | – | – | 61 | 2509 | server 2254 |
| q1__rep1 | 124 | – | – | – | – | – | 86 | 621 | server 2250 |
| q1__rep2 | 124 | – | – | – | – | – | 87 | 784 | server 2223 |
| q64__rep0 | 137 | – | – | – | – | – | 73 | 1733 | server 2254 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| q1__rep0 | 6.8 | 389.0 → 389.0 |
| q64__rep0 | 6.7 | 392.0 → 402.0 |
| q1__rep1 | 24.3 | 393.0 → 422.0 |
| q1__rep2 | 14.5 | 419.0 → 422.0 |

## Failed server groups (kept, not discarded)

- q64 rep 1: only 2126 MiB RAM free; q64 needs 2400
- q64 rep 2: only 2349 MiB RAM free; q64 needs 2400
