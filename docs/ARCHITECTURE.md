# Architecture

```mermaid
flowchart LR
  subgraph host["Windows host"]
    LG[load generator / CLI] -->|SSE| GW
    LG -.->|direct path, R1| V
    subgraph GW["gateway (ours)"]
      VAL[validate + count tokens] --> ADM[admission: bounded queue,<br/>count or token budget, aging]
      ADM --> REL[relay, deadline,<br/>disconnect cleanup]
    end
    S[sampler: nvidia-smi, RSS, /metrics] --> RUN[(results/: records,<br/>manifest, logs)]
    LG --> RUN --> REP[report: tables + charts]
  end
  subgraph docker["Linux container (WSL2)"]
    V[vLLM 0.35.0: continuous batching,<br/>paged KV cache, prefix cache]
    R0[R0: Transformers loop<br/>one request at a time]
  end
  REL -->|one attempt, no retry| V
```

## Who does what

| supplied by vLLM | built in this repository |
|---|---|
| continuous batching, scheduling of token steps | request validation and token/context limits |
| paged KV cache, preemption | admission policy (count / token), fairness, bounded queue |
| automatic prefix caching | deadline, disconnect and permit lifecycle |
| quantization kernels | SSE decoding and error contract |
| engine metrics, `vllm bench serve` | workload builder, load generator, metrics, report, drills |

There is deliberately no second batching loop: the gateway decides *whether and when* a request
reaches the engine, never how tokens are batched.

## Request lifecycle

1. Read at most `max_body_bytes`, validate, apply the chat template, count prompt tokens.
2. Reserve `prompt + max_tokens`. Wait in the bounded queue; the deadline includes this wait.
3. Open the upstream stream (one attempt). Failures here return a truthful HTTP status.
4. Relay content while racing a disconnect listener.
5. On every exit path: close the engine stream (stops the work), **then** release the permit.

## Modules

`config` · `engines/` (fixture, transformers, vllm) · `admission` · `gateway` · `observability` ·
`client` · `sse` · `bench/` (workload, loadgen, sampler, records, stats, quality, servers, runner,
report, provenance) · `drills` · `cli`.
