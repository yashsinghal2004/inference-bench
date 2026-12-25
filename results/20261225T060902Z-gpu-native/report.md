# Benchmark report: 20261225T060902Z-gpu-native

- Model: `Qwen/Qwen2.5-0.5B-Instruct` @ `7ae557604adf`
- Compute device: NVIDIA GeForce GTX 1650 with Max-Q Design, 4096 MiB, 610.62; host: Windows-11-10.0.26300-SP0
- Image: `vllm/vllm-openai:v0.35.0`
- Source hash `40be48817afdf366`, git `not a repository`
- SLO (plan `interactive-qwen0.5b-gtx1650` v1): TTFT ≤ 1.0s, TPOT ≤ 80ms, end-to-end ≤ 8.0s

Rates are mean [min–max] across repetitions; latencies pool all completed requests.
`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).

## Server starts

| server | cold start s | VRAM before → after load MiB |
|---|--:|--:|

## Failed server groups (kept, not discarded)

- native rep 0: only 3384 MiB RAM free; native needs 4000
