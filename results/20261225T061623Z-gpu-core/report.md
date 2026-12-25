# Benchmark report: 20261225T061623Z-gpu-core

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `abd39bd7c93d8123`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v2): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R0 | 3 | 72 | 72 | 0 | 0 | 0 | 100 | 0.42 [0.39–0.46] | 0.42 [0.39–0.46] | 27 [25–30] | 313/594/– | 30/41 | 2234/3086 | 0/0 |
| R1 | 3 | 72 | 72 | 0 | 0 | 0 | 100 | 1.17 [1.16–1.17] | 1.17 [1.16–1.17] | 75 [75–75] | 297/594/– | 8/8 | 828/1110 | –/– |
| R2 | 3 | 72 | 72 | 0 | 0 | 0 | 100 | 1.08 [0.91–1.16] | 1.08 [0.91–1.16] | 69 [59–74] | 313/609/– | 8/15 | 829/1351 | 0/0 |
| R3 | 3 | 72 | 72 | 0 | 0 | 0 | 100 | 1.17 [1.16–1.19] | 1.17 [1.16–1.19] | 75 [74–76] | 312/594/– | 8/8 | 828/1109 | 0/0 |

- R0: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 31 ms, scheduling lag p95 0 ms
- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms

## open-0.25 — short, open loop, 0.25 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 60 | 60 | 0 | 0 | 0 | 30 | 0.07 [0.03–0.09] | 0.23 [0.22–0.25] | 15 [14–16] | 906/1390/– | 205/225 | 13765/15096 | –/– |
| R2 | 3 | 60 | 60 | 0 | 0 | 0 | 28 | 0.06 [0.03–0.08] | 0.23 [0.22–0.25] | 15 [14–16] | 891/1332/– | 205/226 | 13789/15127 | 0/0 |
| R3 | 3 | 60 | 60 | 0 | 0 | 0 | 82 | 0.20 [0.19–0.21] | 0.25 [0.22–0.28] | 16 [14–18] | 601/1655/– | 8/8 | 1109/2171 | 0/1349 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 187 ms, scheduling lag p95 20 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 187 ms, scheduling lag p95 18 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 20 ms

## open-0.5 — short, open loop, 0.5 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 126 | 126 | 0 | 0 | 0 | 9 | 0.04 [0.02–0.05] | 0.43 [0.41–0.48] | 28 [26–31] | 968/1715/1805 | 228/289 | 15492/19281 | –/– |
| R2 | 3 | 126 | 126 | 0 | 0 | 0 | 9 | 0.04 [0.02–0.05] | 0.43 [0.41–0.48] | 28 [26–31] | 984/1636/1793 | 228/291 | 15359/19329 | 0/0 |
| R3 | 3 | 126 | 126 | 0 | 0 | 0 | 71 | 0.34 [0.32–0.37] | 0.48 [0.45–0.54] | 31 [29–34] | 594/1949/2367 | 8/8 | 1117/2469 | 0/1641 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 20 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 21 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 20 ms

## open-1.0 — short, open loop, 1.0 req/s for 90s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 234 | 234 | 0 | 0 | 0 | 2 | 0.01 [0.01–0.02] | 0.78 [0.72–0.90] | 50 [46–57] | 1218/2219/2567 | 295/363 | 19962/23823 | –/– |
| R2 | 3 | 234 | 234 | 0 | 0 | 0 | 2 | 0.01 [0.01–0.02] | 0.78 [0.72–0.90] | 50 [46–57] | 1212/2183/2594 | 294/363 | 19938/23865 | 0/0 |
| R3 | 3 | 234 | 234 | 0 | 0 | 0 | 55 | 0.49 [0.38–0.56] | 0.88 [0.81–1.01] | 56 [52–64] | 883/4233/6084 | 8/8 | 1406/4764 | 562/3925 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 20 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 20 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 18 ms

## open-2.0 — short, open loop, 2.0 req/s for 60s

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R1 | 3 | 324 | 324 | 0 | 0 | 0 | 1 | 0.01 [0.00–0.01] | 1.44 [1.34–1.55] | 92 [86–99] | 2078/7485/8631 | 470/561 | 32032/37545 | –/– |
| R2 | 3 | 324 | 146 | 0 | 178 | 0 | 1 | 0.01 [0.00–0.01] | 0.66 [0.60–0.76] | 42 [38–49] | 1968/3597/3953 | 324/442 | 22376/29434 | 0/0 |
| R3 | 3 | 324 | 285 | 0 | 39 | 0 | 2 | 0.03 [0.02–0.03] | 1.08 [0.95–1.15] | 69 [61–74] | 14687/28560/29343 | 8/8 | 15219/29091 | 14344/28034 |

- R1: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 23 ms
- R2: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 203 ms, scheduling lag p95 22 ms
- R3: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 16 ms

## closed-c8-mixed — mixed, closed loop, concurrency 8

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| R2 | 3 | 96 | 96 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.43 [0.42–0.43] | 27 [27–28] | 5141/6937/– | 215/289 | 18883/19140 | 0/0 |
| R3 | 3 | 96 | 96 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.77 [0.76–0.78] | 49 [49–50] | 9672/10093/– | 8/9 | 10218/10625 | 8593/9676 |
| R3T | 3 | 96 | 96 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.58 [0.50–0.62] | 37 [32–39] | 9953/21156/– | 9/193 | 10594/21703 | 9375/19968 |

- R2: prompt 320 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 188 ms, scheduling lag p95 0 ms
- R3: prompt 320 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms
- R3T: prompt 320 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms

![goodput_vs_load.png](goodput_vs_load.png)

![ttft_vs_load.png](ttft_vs_load.png)

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| R0 | 0 | 18/24 | 8/8 |
| R1 | 0 | 17/24 | 8/8 |
| R2 | 0 | 17/24 | 8/8 |
| R3 | 0 | 17/24 | 8/8 |
| R3T | 0 | 17/24 | 8/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| r0__rep0 | 54 | 46 | 1489 | – | – | – | 25 | 2677 | – |
| r0__rep1 | 49 | 51 | 1489 | – | – | – | 26 | 2745 | – |
| r0__rep2 | 58 | 43 | 1529 | – | – | – | 30 | 968 | – |
| vllm__rep0 | 972 | 84 | 2706 | 23.1 | 64 | 13 | 29 | 745 | gateway_R2 333, gateway_R3T 337, gateway_R3 335 |
| vllm__rep1 | 983 | 78 | 2659 | 23.0 | 64 | 1 | 19 | 983 | gateway_R2 337, gateway_R3T 336, gateway_R3 338 |
| vllm__rep2 | 978 | 82 | 2624 | 19.6 | 55 | 0 | 33 | 444 | gateway_R2 336, gateway_R3T 337, gateway_R3 337 |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| vllm__rep0 | 111.8 | 435.0 → 2362.0 |
| r0__rep0 | 15.5 | 403.0 → 1445.0 |
| r0__rep1 | 10.2 | 403.0 → 1445.0 |
| vllm__rep1 | 101.3 | 403.0 → 2337.0 |
| vllm__rep2 | 110.3 | 404.0 → 2338.0 |
| r0__rep2 | 20.4 | 412.0 → 1466.0 |
