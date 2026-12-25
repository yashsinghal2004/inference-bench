# Runbook

**Stack (full stack not yet run; the gateway image is tested alone):** `ib download`, then `docker compose up --build`. Gateway on
`127.0.0.1:8080`, vLLM on `:8000`, Prometheus on `:9090`. Check panels with
`python scripts/check_queries.py`. Goodput is counted only when the serving config has an `slo`
block; without one the goodput panel stays at 0. **Teardown:** `docker compose down`, or `ib down` for
benchmark containers.

| symptom | evidence | mitigation | verify |
|---|---|---|---|
| 503 `backend_unavailable` | `/health/ready` is 503; `up{job="vllm"}==0` | `docker compose logs vllm`; restart it | ready returns 200, then one `ib chat` |
| 429 `queue_full` | `gateway_queued_requests` at limit | reduce offered load; do not just raise `max_queue` (it adds latency) | 429 rate falls, queue drains |
| 503 `queue_timeout` | queue wait p95 near the deadline | lower load or `max_output_tokens` | queue wait p95 falls |
| `deadline_exceeded` mid-stream | TPOT up; `vllm:num_requests_running` > 1 | set `max_active: 1` on this GPU (see the batching finding) | TPOT and e2e recover |
| active > 0 but no tokens | alert `PermitsStuck` | restart the gateway (permits are in memory) | `gateway_active_requests` returns to 0 |
| vLLM fails to start | OOM in its log | close GPU apps; lower `--gpu-memory-utilization` or `--max-model-len` | `/health` 200 |
| runs killed or timings erratic | host RAM near zero | close other programs before benchmarking | `ib doctor` shows free RAM |

**Rollback.** Configuration is in files: restore the previous `configs/*.yaml` or image tag and
restart. Nothing is migrated and no state persists.

**Drills.** `ib failure-drill` covers these paths against the simulated backend. Drills against a
live vLLM (saturation, disconnect, paused and killed backend, recovery) are written in
`scripts/live_checks.py` and **not yet performed**.
