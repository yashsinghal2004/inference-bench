# Engineering decision record

| # | decision | alternatives | why | revisit when |
|--:|---|---|---|---|
| 1 | Run vLLM in the official Linux container | native Windows fork; own WSL distro | supported platform, pinned by tag, no driver or global changes | a bare-metal Linux GPU is available |
| 2 | Qwen2.5-0.5B-Instruct FP16 | SmolLM2-360M; Qwen3-0.6B | Apache-2.0, no remote code, fits 4 GB | more VRAM |
| 3 | Gateway never batches; vLLM does | own batching loop | a second batcher would fight the engine's scheduler | never for this scope |
| 4 | Reserve prompt + max_tokens per request | read engine KV stats; count only | cheap, deterministic, never under-estimates; over-reserves on early EOS and shared prefixes | KV memory becomes the constraint |
| 5 | FIFO with bypass until the head ages | strict FIFO; shortest first; priorities | strict FIFO wastes capacity; shortest-first starves long requests | multiple tenants |
| 6 | No retries in the gateway | retry on connect errors | a retry after partial work can generate twice | idempotency keys exist |
| 7 | Client-side timing, records as the source of truth | server metrics only | measures what a user sees; reports are rebuildable | load generator becomes the bottleneck |
| 8 | Cap vLLM at one running request **on this GPU** | token budget; native model code; 4-bit | only tested option that avoids the batching collapse | the collapse is fixed, or another GPU/version |
| 9 | CPU: queue of 1, not 64, when one request costs about the whole TTFT budget | deep queue; no queue | a second queued request cannot meet the target | service time or SLO changes |

## Measured basis

**Decision 8** ([report](../results/20261225T061623Z-gpu-core/report.md), 3 repetitions). Goodput
at 0.25 / 0.5 / 1.0 requests/s: stock 0.07 / 0.04 / 0.01, capped 0.20 / 0.34 / 0.49. Quality
17/24 both. **The predeclared rule rejects it**: at 2.0 requests/s, the load that rule names, the
capped setup had 12 % timeouts (limit 1 %). Choosing it for loads up to 1.0 is a judgement made
after seeing the data, and is labelled as such. The rule was badly chosen: it judged a load far
beyond capacity. A better one would name the highest load where the SLO is still attainable.

- Native model code (`--model-impl vllm`) still took ~193 ms per token at concurrency 2.
- A 700-token budget admits two or three requests, so it re-enters the slow regime
  (0.58 vs 0.77 completed requests/s on mixed lengths). Long and short requests were treated
  alike (median wait 8.9 s vs 9.5 s); no starvation was seen.
- `bitsandbytes` 4-bit is not a supported method in vLLM 0.35.0.

**Correction to decision 8** ([comparison](CORRECTED_RESULTS.md)). The figures above come from
arrival schedules that the later "confirmation" partly reused. On independent schedules the cap's
goodput at 1.0 requests/s is much lower, though still above stock, and it fails harder at 2.0.
Treat the size of the gain as unsettled.

**Decision 9** ([report](../results/20261225T080639Z-cpu-admission/report.md)). Predeclared rule
met: at 0.30 requests/s the ranges do not overlap (0.12–0.17 vs 0.01–0.02). At 0.08 both are
equal; the short queue rejects 3 of 27 requests there, which the long queue would have served,
some of them late.

**Re-measured on independent schedules** ([comparisons](CORRECTED_RESULTS.md)): at 0.30
requests/s, queue 1 against 64 gave 0.164 against 0.019 compliant requests/s, and 0.148 against
0.024 on a disjoint set. Brief battery periods are noted in those runs.

**Decision to reproduce yourself:** run `ib bench configs/suites/cpu-admission.yaml` (45 minutes,
no GPU), then explain why the 64-deep queue's goodput *falls* as load rises.
