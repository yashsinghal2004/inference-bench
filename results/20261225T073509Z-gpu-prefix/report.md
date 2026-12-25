# Benchmark report: 20261225T073509Z-gpu-prefix

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `abd39bd7c93d8123`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v2): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## repeated-c1 — repeated, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| cache-off | 3 | 72 | 72 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.58 [0.57–0.58] | 37 [37–37] | 1188/1203/– | 8/9 | 1719/1735 | –/– |
| cache-on | 3 | 72 | 72 | 0 | 0 | 0 | 96 | 1.25 [1.19–1.28] | 1.30 [1.24–1.33] | 83 [79–85] | 172/253/– | 8/10 | 711/998 | –/– |

- cache-off: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms
- cache-on: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms

## unique-c1 — unique, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| cache-off | 3 | 72 | 72 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.58 [0.57–0.58] | 37 [37–37] | 1188/1203/– | 9/10 | 1734/1819 | –/– |
| cache-on | 3 | 72 | 72 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.58 [0.58–0.58] | 37 [37–37] | 1187/1203/– | 8/9 | 1719/1750 | –/– |

- cache-off: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms
- cache-on: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| cache-off__rep0 | 61 | 96 | 2382 | 1.1 | 1 | 0 | 35 | 658 | – |
| cache-off__rep1 | 62 | 97 | 2336 | 1.1 | 1 | 0 | 29 | 921 | – |
| cache-off__rep2 | 63 | 97 | 2336 | 1.1 | 1 | 0 | 24 | 1273 | – |
| cache-on__rep0 | 45 | 96 | 2386 | 1.1 | 1 | 0 | 23 | 1191 | – |
| cache-on__rep1 | 44 | 94 | 2353 | 1.1 | 1 | 0 | 41 | 859 | – |
| cache-on__rep2 | 45 | 96 | 2336 | 1.1 | 1 | 0 | 25 | 1356 | – |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| cache-on__rep0 | 104.2 | 421.0 → 2362.0 |
| cache-off__rep0 | 107.7 | 428.0 → 2358.0 |
| cache-on__rep1 | 112.5 | 423.0 → 2329.0 |
| cache-off__rep1 | 116.1 | 387.0 → 2318.0 |
| cache-off__rep2 | 108.8 | 378.0 → 2312.0 |
| cache-on__rep2 | 106.4 | 378.0 → 2312.0 |
