# Benchmark report: 20261225T075424Z-gpu-quant

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `inference-bench/vllm-quant:0.35.0`
- Source hash `abd39bd7c93d8123`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v2): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## closed-c1-short — short, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| fp16 | 3 | 72 | 72 | 0 | 0 | 0 | 100 | 1.17 [1.17–1.18] | 1.17 [1.17–1.18] | 75 [75–75] | 297/594/– | 8/8 | 813/1109 | –/– |

- fp16: prompt 128 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms

## closed-c1-long — long, closed loop, concurrency 1

| target | reps | offered | ok | rejected | timeout | failed | good % | goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | E2E p50/p95 ms | queue p50/p95 ms |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| fp16 | 3 | 72 | 72 | 0 | 0 | 0 | 0 | 0.00 [0.00–0.00] | 0.57 [0.57–0.58] | 36 [36–37] | 1187/1469/– | 8/9 | 1719/2000 | –/– |

- fp16: prompt 512 / output 64 tokens (mean), 0 stopped early, inter-chunk p50 15 ms, scheduling lag p95 0 ms

## Output quality (greedy, normal stopping)

| target | rep | exact | JSON parsed |
|---|--:|--:|--:|
| fp16 | 0 | 17/24 | 8/8 |

## Resources (1 s sampling, during measured cells)

GPU and VRAM are whole-device (desktop included). `–` means not sampled.

| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running | peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|
| fp16__rep0 | 47 | 97 | 2336 | 1.1 | 1 | 0 | 25 | 1042 | – |
| fp16__rep1 | 49 | 97 | 2320 | 1.1 | 1 | 0 | 20 | 1214 | – |
| fp16__rep2 | 46 | 96 | 2320 | 1.1 | 1 | 0 | 28 | 891 | – |

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|
| fp16__rep0 | 99.8 | 378.0 → 2312.0 |
| fp16__rep1 | 99.1 | 378.0 → 2296.0 |
| fp16__rep2 | 92.4 | 362.0 → 2296.0 |

## Failed server groups (kept, not discarded)

- bnb4 rep 0: server exited before becoming ready: http://127.0.0.1:8000/health
- bnb4 rep 1: server exited before becoming ready: http://127.0.0.1:8000/health
- bnb4 rep 2: server exited before becoming ready: http://127.0.0.1:8000/health
