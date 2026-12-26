# Benchmark report: 20261226T054303Z-cpu-confirm-v3

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: CPU only (Intel64 Family 6 Model 141 Stepping 1, GenuineIntel); host: Windows-11-10.0.26300-SP0
- Image: `none (host Python)`
- Source hash `c7663de3d806b3f9`, git `943b928333573d98d6a0ccaa612aa8db98a91d70`
- SLO (plan `cpu-admission-and-int8-qwen0.5b` v3): TTFT ≤ 5.0s, TPOT ≤ 250ms, end-to-end ≤ 30.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## Per repetition

Compliant = completed within every latency target. A repetition is one sample; the
requests inside it are not independent repetitions.

| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |
|---|---|--:|--:|--:|--:|--:|

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|

## Failed server groups (kept, not discarded)

- q1 rep 0: running on battery; this suite requires mains power
- q64 rep 0: running on battery; this suite requires mains power
- q1 rep 1: running on battery; this suite requires mains power
- q64 rep 1: running on battery; this suite requires mains power
- q1 rep 2: running on battery; this suite requires mains power
- q64 rep 2: running on battery; this suite requires mains power
