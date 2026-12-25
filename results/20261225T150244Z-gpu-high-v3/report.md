# Benchmark report: 20261225T150244Z-gpu-high-v3

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `f7876be478eb0d1f`, git `999da100f93db0fcf8dd3ea05ecb430e23a33c9d`
- SLO (plan `interactive-qwen0.5b-gtx1650` v3): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## open-1.0 — short, open loop, 1.0 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 265 | 264 | 0 | 0 | 1 | 0 | 0.00 [0.00–0.00] | 0.88 [0.83–0.92] | 56 [53–59] | 1368/2285/2546 | 315/403 | 21317/26411 | –/– |
| R2 | 3 | 265 | 265 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.88 [0.84–0.91] | 56 [54–58] | 1371/2286/2731 | 324/403 | 21507/26523 | 0/0 |
| R3 | 3 | 265 | 265 | 0 | 0 | 0 | 20 | 0.19 [0.12–0.30] | 0.98 [0.94–1.01] | 63 [60–65] | 2518/5776/6305 | 8/12 | 3061/6385 | 2187/5450 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 196 ms, scheduling lag p95 23 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 196 ms, scheduling lag p95 21 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 16 ms

## open-2.0 — short, open loop, 2.0 req/s for 60s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 343 | 343 | 0 | 0 | 0 | 1 | 0.01 [0.00–0.01] | 1.50 [1.36–1.61] | 96 [87–103] | 2703/7777/9566 | 495/558 | 34571/38181 | –/– |
| R2 | 3 | 343 | 131 | 0 | 212 | 0 | 1 | 0.01 [0.00–0.01] | 0.59 [0.56–0.61] | 38 [36–39] | 2036/3684/4364 | 304/429 | 22386/28950 | 0/0 |
| R3 | 3 | 343 | 273 | 1 | 69 | 0 | 1 | 0.02 [0.00–0.03] | 1.02 [0.93–1.10] | 65 [60–70] | 16548/29070/29331 | 8/9 | 17077/29616 | 16000/28725 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 204 ms, scheduling lag p95 21 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 199 ms, scheduling lag p95 20 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 18 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Per repetition

Compliant = completed within every latency target. A repetition is one sample; the
requests inside it are not independent repetitions.

| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |
|---|---|--:|--:|--:|--:|--:|
| open-1.0 | R1 | 0 | 0 / 85 | 0.000 | 84 | 0 |
| open-1.0 | R1 | 1 | 0 / 90 | 0.000 | 90 | 0 |
| open-1.0 | R1 | 2 | 0 / 90 | 0.000 | 90 | 0 |
| open-1.0 | R2 | 0 | 0 / 85 | 0.000 | 85 | 0 |
| open-1.0 | R2 | 1 | 0 / 90 | 0.000 | 90 | 0 |
| open-1.0 | R2 | 2 | 0 / 90 | 0.000 | 90 | 0 |
| open-1.0 | R3 | 0 | 27 / 85 | 0.298 | 85 | 0 |
| open-1.0 | R3 | 1 | 14 / 90 | 0.154 | 90 | 0 |
| open-1.0 | R3 | 2 | 11 / 90 | 0.124 | 90 | 0 |
| open-2.0 | R1 | 0 | 1 / 112 | 0.014 | 112 | 0 |
| open-2.0 | R1 | 1 | 0 / 103 | 0.000 | 103 | 0 |
| open-2.0 | R1 | 2 | 1 / 128 | 0.013 | 128 | 0 |
| open-2.0 | R2 | 0 | 1 / 112 | 0.014 | 41 | 71 |
| open-2.0 | R2 | 1 | 0 / 103 | 0.000 | 44 | 59 |
| open-2.0 | R2 | 2 | 1 / 128 | 0.013 | 46 | 82 |
| open-2.0 | R3 | 0 | 3 / 112 | 0.033 | 91 | 21 |
| open-2.0 | R3 | 1 | 0 / 103 | 0.000 | 98 | 5 |
| open-2.0 | R3 | 2 | 2 / 128 | 0.022 | 84 | 43 |

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| R1 | 0 | 17/24 | 8/8 |
| R2 | 0 | 17/24 | 8/8 |
| R3 | 0 | 17/24 | 8/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| vllm__rep0 | 345 | 94 | 2448 | 23.1 | 64 | 9 | 55 | 921 | gateway_R2 340, gateway_R3 336 |
| vllm__rep1 | 342 | 94 | 2472 | 23.1 | 64 | 2 | 55 | 817 | gateway_R2 336, gateway_R3 336 |
| vllm__rep2 | 338 | 95 | 2483 | 23.1 | 64 | 12 | 59 | 828 | gateway_R2 337, gateway_R3 337 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 136.5 | 139.0 → 2078.0 |
| vllm__rep1 | 160.0 | 185.0 → 2073.0 |
| vllm__rep2 | 195.6 | 225.0 → 2160.0 |
