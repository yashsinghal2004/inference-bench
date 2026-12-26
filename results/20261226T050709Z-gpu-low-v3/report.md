# Benchmark report: 20261226T050709Z-gpu-low-v3

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `c7663de3d806b3f9`, git `943b928333573d98d6a0ccaa612aa8db98a91d70`
- SLO (plan `interactive-qwen0.5b-gtx1650` v3): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## open-0.5 — short, open loop, 0.5 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 128 | 128 | 0 | 0 | 0 | 6 | 0.03 [0.02–0.04] | 0.44 [0.41–0.50] | 28 [26–32] | 969/1561/1829 | 228/278 | 15460/18988 | –/– |
| R2 | 3 | 128 | 128 | 0 | 0 | 0 | 6 | 0.03 [0.02–0.04] | 0.44 [0.41–0.50] | 28 [26–32] | 971/1610/1955 | 226/278 | 15438/18933 | 0/0 |
| R3 | 3 | 128 | 128 | 0 | 0 | 0 | 79 | 0.39 [0.37–0.42] | 0.49 [0.46–0.56] | 32 [29–36] | 573/1596/2108 | 8/8 | 1094/2113 | 0/1275 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 192 ms, scheduling lag p95 20 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 192 ms, scheduling lag p95 21 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 22 ms

## open-0.25 — short, open loop, 0.25 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 57 | 57 | 0 | 0 | 0 | 19 | 0.04 [0.01–0.07] | 0.22 [0.16–0.26] | 14 [11–17] | 863/1217/– | 198/233 | 13508/15627 | –/– |
| R2 | 3 | 57 | 57 | 0 | 0 | 0 | 19 | 0.04 [0.02–0.05] | 0.22 [0.16–0.26] | 14 [11–17] | 869/1207/– | 199/233 | 13513/15619 | 0/0 |
| R3 | 3 | 57 | 57 | 0 | 0 | 0 | 93 | 0.22 [0.18–0.26] | 0.24 [0.19–0.29] | 15 [12–18] | 573/1198/– | 8/8 | 1087/1713 | 0/759 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 191 ms, scheduling lag p95 22 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 191 ms, scheduling lag p95 20 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 21 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Per repetition

Compliant = completed within every latency target. A repetition is one sample; the
requests inside it are not independent repetitions.

| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |
|---|---|--:|--:|--:|--:|--:|
| open-0.25 | R1 | 0 | 5 / 17 | 0.068 | 17 | 0 |
| open-0.25 | R1 | 1 | 1 / 24 | 0.011 | 24 | 0 |
| open-0.25 | R1 | 2 | 5 / 16 | 0.051 | 16 | 0 |
| open-0.25 | R2 | 0 | 4 / 17 | 0.054 | 17 | 0 |
| open-0.25 | R2 | 1 | 2 / 24 | 0.022 | 24 | 0 |
| open-0.25 | R2 | 2 | 5 / 16 | 0.051 | 16 | 0 |
| open-0.25 | R3 | 0 | 16 / 17 | 0.216 | 17 | 0 |
| open-0.25 | R3 | 1 | 22 / 24 | 0.265 | 24 | 0 |
| open-0.25 | R3 | 2 | 15 / 16 | 0.176 | 16 | 0 |
| open-0.5 | R1 | 0 | 2 / 40 | 0.021 | 40 | 0 |
| open-0.5 | R1 | 1 | 2 / 39 | 0.021 | 39 | 0 |
| open-0.5 | R1 | 2 | 4 / 49 | 0.041 | 49 | 0 |
| open-0.5 | R2 | 0 | 2 / 40 | 0.021 | 40 | 0 |
| open-0.5 | R2 | 1 | 2 / 39 | 0.021 | 39 | 0 |
| open-0.5 | R2 | 2 | 4 / 49 | 0.041 | 49 | 0 |
| open-0.5 | R3 | 0 | 32 / 40 | 0.372 | 40 | 0 |
| open-0.5 | R3 | 1 | 32 / 39 | 0.377 | 39 | 0 |
| open-0.5 | R3 | 2 | 37 / 49 | 0.422 | 49 | 0 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| vllm__rep0 | 395 | 66 | 2144 | 4.3 | 12 | 0 | 28 | 969 | gateway_R2 338, gateway_R3 336 |
| vllm__rep1 | 418 | 69 | 2132 | 5.1 | 14 | 0 | 30 | 1121 | gateway_R2 336, gateway_R3 338 |
| vllm__rep2 | 399 | 58 | 2141 | 6.5 | 18 | 0 | 28 | 1022 | gateway_R2 339, gateway_R3 338 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 104.8 | 184.0 → 2117.0 |
| vllm__rep1 | 117.8 | 174.0 → 2114.0 |
| vllm__rep2 | 123.4 | 162.0 → 2088.0 |
