# API

The gateway binds to `127.0.0.1:8080` by default and has **no authentication**. Do not expose it.

## `POST /v1/chat/completions` (documented subset, streaming only)

| field | type | notes |
|---|---|---|
| `model` | string | must equal the served model id |
| `messages` | 1–64 of `{role, content}` | roles: system, user, assistant; text only |
| `max_tokens` | int ≥ 1 | default 64; capped by `max_output_tokens` |
| `temperature` | 0–2 | default 0 (greedy) |
| `top_p` | (0, 1] | |
| `seed` | int | |
| `ignore_eos` | bool | forced-length runs only; never used for quality |
| `stream` | `true` | `false` is rejected |
| `stream_options` | object | accepted for OpenAI client compatibility; usage is always sent |

Any other field is rejected with 400, never silently ignored.

### Stream

SSE: a role-only delta, content deltas, a delta carrying `finish_reason` (`stop` or `length`), a
usage event (`choices: []`), then `data: [DONE]`. While streaming, content events may carry
`usage.completion_tokens` (cumulative). One event is **not** necessarily one token.

A failure after the stream has started sends `data: {"error": {...}}` and ends **without**
`[DONE]`. The gateway never retries, so it cannot generate an answer twice.

Response headers: `x-trace-id`, `x-queue-wait-ms`, `x-backend`.

### Errors before the stream starts

| status | code | meaning |
|--:|---|---|
| 400 | `invalid_request`, `input_too_long`, `output_too_long`, `context_exceeded`, `exceeds_token_budget` | fix the request |
| 404 | `model_not_found` | |
| 413 | `body_too_large` | |
| 429 | `queue_full` | bounded queue is full; `retry-after: 1` |
| 503 | `queue_timeout` | deadline expired while waiting |
| 503 | `backend_unavailable` | engine unreachable |
| 502 / 504 | `upstream_error` / `upstream_timeout` | engine failed or did not answer |

Mid-stream codes: `deadline_exceeded`, `upstream_failed`, `upstream_truncated`,
`upstream_malformed`, `upstream_timeout`.

## Other endpoints

- `GET /health/live`: the process is up.
- `GET /health/ready`: 200 only if the backend answers; returns the backend name.
- `GET /metrics`: Prometheus text (`gateway_*`). Engine metrics (`vllm:*`) come from vLLM itself.
