# Benchmark report: 20261225T111839Z-gpu-confirm

> **PARTIAL RUN — interrupted before every planned cell completed.**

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
| R1 | 1 | 38 | 38 | 0 | 0 | 0 | 13 | 0.05 [0.05–0.05] | 0.41 [0.41–0.41] | 26 [26–26] | 971/1715/– | 222/267 | 15066/18204 | –/– |
| R3 | 1 | 38 | 38 | 0 | 0 | 0 | 68 | 0.31 [0.31–0.31] | 0.45 [0.45–0.45] | 29 [29–29] | 626/2002/– | 8/14 | 1234/2518 | 0/1674 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 191 ms, scheduling lag p95 23 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 23 ms

## open-1.0 — short, open loop, 1.0 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 1 | 70 | 70 | 0 | 0 | 0 | 1 | 0.01 [0.01–0.01] | 0.72 [0.72–0.72] | 46 [46–46] | 1101/2116/– | 282/331 | 18760/22128 | –/– |
| R3 | 1 | 70 | 70 | 0 | 0 | 0 | 49 | 0.40 [0.40–0.40] | 0.82 [0.82–0.82] | 52 [52–52] | 1018/4154/– | 8/11 | 1549/4674 | 649/3847 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 193 ms, scheduling lag p95 17 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 23 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| vllm__rep0 | 246 | 72 | 2358 | 8.9 | 25 | 0 | 55 | 742 | gateway_R3 336 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 140.5 | 426.0 → 2336.0 |
