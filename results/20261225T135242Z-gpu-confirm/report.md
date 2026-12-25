# Benchmark report: 20261225T135242Z-gpu-confirm

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `3c8d187b422c1444`, git `dea442c8de1d2c3d7e6dc957e3f7f839126b6b9a`
- SLO (plan `interactive-qwen0.5b-gtx1650` v2): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## open-0.5 — short, open loop, 0.5 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 124 | 124 | 0 | 0 | 0 | 7 | 0.03 [0.00–0.05] | 0.42 [0.41–0.46] | 27 [26–29] | 968/1706/1818 | 229/260 | 15560/17942 | –/– |
| R3 | 3 | 124 | 124 | 0 | 0 | 0 | 77 | 0.36 [0.32–0.39] | 0.48 [0.45–0.52] | 30 [29–33] | 597/1959/2474 | 8/8 | 1115/2487 | 0/1623 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 192 ms, scheduling lag p95 21 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 18 ms

## open-1.0 — short, open loop, 1.0 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 234 | 234 | 0 | 0 | 0 | 1 | 0.01 [0.00–0.01] | 0.77 [0.72–0.87] | 50 [46–56] | 1220/2059/2322 | 296/362 | 19943/24151 | –/– |
| R3 | 3 | 234 | 234 | 0 | 0 | 0 | 47 | 0.41 [0.30–0.49] | 0.87 [0.82–0.99] | 56 [52–63] | 1037/4551/6012 | 8/9 | 1563/5087 | 718/4226 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 194 ms, scheduling lag p95 20 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 19 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| vllm__rep0 | 270 | 70 | 2068 | 8.3 | 23 | 0 | 32 | 975 | gateway_R3 338 |
| vllm__rep1 | 279 | 77 | 2056 | 7.6 | 21 | 0 | 25 | 959 | gateway_R3 338 |
| vllm__rep2 | 278 | 83 | 2061 | 12.5 | 35 | 0 | 29 | 880 | gateway_R3 336 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 118.4 | 73.0 → 2026.0 |
| vllm__rep1 | 127.0 | 84.0 → 2034.0 |
| vllm__rep2 | 115.6 | 71.0 → 2006.0 |
