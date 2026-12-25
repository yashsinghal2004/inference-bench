# Benchmark report: 20261225T061217Z-gpu-native

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `abd39bd7c93d8123`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v1): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| native | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 1.23 [1.23–1.23] | 1.23 [1.23–1.23] | 79 [79–79] | 297/–/– | 8/– | 812/– | –/– |

- native: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 – ms

## closed-c2-short — short, closed loop, concurrency 2

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| native | 1 | 8 | 8 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.16 [0.16–0.16] | 10 [10–10] | 617/–/– | 193/– | 12773/– | –/– |

- native: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms

## closed-c4-short — short, closed loop, concurrency 4

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| native | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.29 [0.29–0.29] | 19 [19–19] | 1469/–/– | 191/– | 13531/– | –/– |

- native: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| native | 0 | 17/24 | 8/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| native__rep0 | 87 | 98 | 2393 | 1.4 | 4 | 0 | 31 | 997 | – |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| native__rep0 | 116.9 | 455.0 → 2365.0 |
