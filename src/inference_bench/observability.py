"""Gateway Prometheus metrics. Labels are low-cardinality and never contain request content."""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 64)


class Metrics:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        r = self.registry
        self.requests = Counter(
            "gateway_requests", "Requests by final outcome", ["outcome"], registry=r
        )
        self.good = Counter("gateway_slo_good", "Completed within the latency SLO", registry=r)
        self.queue_wait = Histogram(
            "gateway_queue_wait_seconds", "Admission wait", buckets=BUCKETS, registry=r
        )
        self.ttft = Histogram(
            "gateway_ttft_seconds", "Arrival to first content", buckets=BUCKETS, registry=r
        )
        self.e2e = Histogram(
            "gateway_e2e_seconds", "Arrival to stream end", buckets=BUCKETS, registry=r
        )
        self.tokens = Counter(
            "gateway_output_tokens", "Output tokens reported by the engine", registry=r
        )
        self.active = Gauge("gateway_active_requests", "Admitted and running", registry=r)
        self.queued = Gauge("gateway_queued_requests", "Waiting for admission", registry=r)
        self.reserved = Gauge("gateway_reserved_tokens", "Token reservations held", registry=r)
