# Benchmark report: 20261226T054242Z-gpu-confirm-v3

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `c7663de3d806b3f9`, git `943b928333573d98d6a0ccaa612aa8db98a91d70`
- SLO (plan `interactive-qwen0.5b-gtx1650` v3): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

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

- vllm rep 0: running on battery; this suite requires mains power
- vllm rep 1: running on battery; this suite requires mains power
- vllm rep 2: running on battery; this suite requires mains power
