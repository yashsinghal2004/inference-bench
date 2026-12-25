# Benchmark report: 20261224T102349Z-gpu-pilot

> **PILOT RUN — real model, exploratory only, not comparison evidence.**

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `d6529572977aa44d`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v1): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 0.26 [0.26–0.26] | 0.26 [0.26–0.26] | 16 [16–16] | 367/–/– | 57/– | 3977/– | 0/– |
| R1 | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 1.21 [1.21–1.21] | 1.21 [1.21–1.21] | 77 [77–77] | 312/–/– | 8/– | 828/– | –/– |
| R2 | 1 | 8 | 8 | 0 | 0 | 0 | 100 | 1.21 [1.21–1.21] | 1.21 [1.21–1.21] | 77 [77–77] | 312/–/– | 8/– | 828/– | 0/– |

- R0: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 47 ms, scheduling lag p95 – ms
- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 – ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 – ms

## closed-c4-short — short, closed loop, concurrency 4

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 1 | 16 | 16 | 0 | 0 | 0 | 6 | 0.01 [0.01–0.01] | 0.21 [0.21–0.21] | 13 [13–13] | 15056/–/– | 68/– | 19172/– | 14633/– |
| R1 | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.29 [0.29–0.29] | 18 [18–18] | 1516/–/– | 191/– | 13953/– | –/– |
| R2 | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.29 [0.29–0.29] | 18 [18–18] | 1515/–/– | 192/– | 13961/– | 0/– |

- R0: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 63 ms, scheduling lag p95 – ms
- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms

## closed-c4-long — long, closed loop, concurrency 4

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.21 [0.21–0.21] | 14 [14–14] | 15413/–/– | 56/– | 18906/– | 14117/– |
| R1 | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.23 [0.23–0.23] | 15 [15–15] | 5485/–/– | 193/– | 17672/– | –/– |
| R2 | 1 | 16 | 16 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.23 [0.23–0.23] | 14 [14–14] | 5469/–/– | 194/– | 17695/– | 0/– |

- R0: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 47 ms, scheduling lag p95 – ms
- R1: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms
- R2: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 – ms

## closed-c16-mixed — mixed, closed loop, concurrency 16

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 1 | 48 | 48 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.64 [0.64–0.64] | 41 [41–41] | 9742/12547/– | 244/354 | 25016/25406 | –/– |
| R2 | 1 | 48 | 48 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.63 [0.63–0.63] | 41 [41–41] | 9977/12573/– | 244/354 | 25312/25390 | 0/0 |

- R1: prompt 320 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 0 ms
- R2: prompt 320 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 0 ms

## closed-c32-mixed — mixed, closed loop, concurrency 32

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 1 | 64 | 64 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.87 [0.87–0.87] | 56 [56–56] | 13625/23859/– | 353/495 | 36492/45907 | –/– |
| R2 | 1 | 64 | 0 | 0 | 64 | 0 | 0 | 0.00 [0.00–0.00] | 0.00 [0.00–0.00] | 0 [0–0] | –/–/– | –/– | –/– | –/– |

- R1: prompt 320 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 0 ms
- R2: prompt 0 / output 0 tokens (mean), 0 stopped early, inter-chunk p50 – ms, scheduling lag p95 0 ms

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| R0 | 0 | 18/24 | 8/8 |
| R1 | 0 | 17/24 | 8/8 |
| R2 | 0 | 17/24 | 8/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| r0__rep0 | 170 | 39 | 1452 | – | – | – | 64 | 869 | – |
| vllm__rep0 | 372 | 98 | 2421 | 23.1 | 32 | 20 | 55 | 1099 | gateway_R2 336 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 134.0 | 360.0 → 2314.0 |
| r0__rep0 | 22.3 | 349.0 → 1389.0 |
