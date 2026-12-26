# Benchmark report: 20261226T060143Z-gpu-confirm-v3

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
| R1 | 3 | 145 | 145 | 0 | 0 | 0 | 3 | 0.01 [0.00–0.04] | 0.49 [0.43–0.54] | 31 [28–34] | 985/1725/2027 | 241/289 | 16214/19858 | –/– |
| R3 | 3 | 145 | 145 | 0 | 0 | 0 | 78 | 0.43 [0.37–0.49] | 0.55 [0.49–0.59] | 35 [31–38] | 610/1854/2435 | 8/9 | 1138/2380 | 31/1541 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 193 ms, scheduling lag p95 21 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 20 ms

## open-1.0 — short, open loop, 1.0 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 233 | 233 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.01] | 0.76 [0.68–0.88] | 49 [43–56] | 1263/2085/2554 | 295/349 | 19943/23732 | –/– |
| R3 | 3 | 233 | 233 | 0 | 0 | 0 | 43 | 0.36 [0.25–0.47] | 0.84 [0.76–0.96] | 54 [49–61] | 1170/5831/7110 | 8/10 | 1704/6409 | 828/5512 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 194 ms, scheduling lag p95 21 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 8 ms, scheduling lag p95 19 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Per repetition

Compliant = completed within every latency target. A repetition is one sample; the
requests inside it are not independent repetitions.

| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |
|---|---|--:|--:|--:|--:|--:|
| open-0.5 | R1 | 0 | 0 / 52 | 0.000 | 52 | 0 |
| open-0.5 | R1 | 1 | 0 / 51 | 0.000 | 51 | 0 |
| open-0.5 | R1 | 2 | 4 / 42 | 0.041 | 42 | 0 |
| open-0.5 | R3 | 0 | 38 / 52 | 0.434 | 52 | 0 |
| open-0.5 | R3 | 1 | 33 / 51 | 0.370 | 51 | 0 |
| open-0.5 | R3 | 2 | 42 / 42 | 0.491 | 42 | 0 |
| open-1.0 | R1 | 0 | 1 / 90 | 0.010 | 90 | 0 |
| open-1.0 | R1 | 1 | 0 / 74 | 0.000 | 74 | 0 |
| open-1.0 | R1 | 2 | 0 / 69 | 0.000 | 69 | 0 |
| open-1.0 | R3 | 0 | 23 / 90 | 0.245 | 90 | 0 |
| open-1.0 | R3 | 1 | 34 / 74 | 0.374 | 74 | 0 |
| open-1.0 | R3 | 2 | 43 / 69 | 0.474 | 69 | 0 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| vllm__rep0 | 257 | 83 | 2070 | 10.8 | 30 | 0 | 39 | 907 | gateway_R3 337 |
| vllm__rep1 | 248 | 80 | 2096 | 8.3 | 24 | 0 | 49 | 1587 | gateway_R3 336 |
| vllm__rep2 | 269 | 76 | 2097 | 7.6 | 21 | 0 | 27 | 1278 | gateway_R3 337 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 136.0 | 63.0 → 2068.0 |
| vllm__rep1 | 185.3 | 93.0 → 2028.0 |
| vllm__rep2 | 136.3 | 134.0 → 2068.0 |
