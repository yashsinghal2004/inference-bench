# Hardware and compatibility (measured 2026-12-24)

| item | value |
|---|---|
| OS | Windows 11 Home Single Language, build 26300, x86-64 |
| CPU | Intel i5-11260H, 6 cores / 12 threads |
| RAM | 15.7 GB; 0.25–4.5 GB free during this work |
| GPU | GTX 1650 Max-Q, 4096 MiB, compute capability 7.5, 40 W class |
| Driver | 610.62, CUDA 13.3 |
| Runtime | Docker Desktop 4.54.0 on WSL2 (kernel 6.6.87), 7.6 GB VM |
| Container | vLLM 0.35.0, torch 2.14.0+cu132, CUDA 13.2, transformers 5.25.1 |
| Host | Python 3.12, torch 2.9.1 CPU, transformers 4.57.3 |

## What works

| profile | verdict |
|---|---|
| Fixture | works |
| Local CPU, 0.5B float32 | works; about 2.3 GB process RSS, ~12 output tokens/s |
| GPU, 0.5B FP16, vLLM | loads and serves; ~112–153 s cold start in WSL2; batched decode is pathologically slow; best goodput with one running request |
| Native Windows vLLM | not supported by vLLM; not attempted |

vLLM's documented minimum is compute capability 7.5, which this card just meets. Below 8.0 there
is no FlashAttention 2, so vLLM selected Triton attention, and it used its Transformers modeling
backend for Qwen2. The log also reports unavailable pinned memory under WSL2.

## Memory estimate versus observation

- Weights: 494 M parameters × 2 bytes ≈ 0.92 GiB (vLLM reported 0.92 GiB).
- KV per token: 24 layers × 2 (K, V) × 2 KV heads × 64 dim × 2 bytes = **12 KiB**.
- At `--gpu-memory-utilization 0.75`, vLLM reported 832 blocks (0.61 GiB) = 53,248 tokens,
  which equals 53,248 × 12 KiB. That is about 277 concurrent 192-token requests, so KV memory
  is not the constraint here: peak observed KV use was 23 %.
- Whole-device VRAM: about 0.35 GiB desktop before load, about 2.3–2.4 GiB with vLLM.
- Host RAM is the practical limit: the Docker VM holds about 5 GB during GPU runs.
  Several runs were stopped by critically low memory.

7B-class models are not expected to fit in 4 GB; none was tried.
