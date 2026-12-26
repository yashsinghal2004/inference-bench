"""Metric definitions (see docs/METHODOLOGY.md). Pure functions of request records."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from ..config import SLO
from .records import STATUSES, RequestRecord

MIN_SAMPLES = {50: 1, 95: 20, 99: 100}
METRIC_VERSION = 2


def percentile(values: Sequence[float], q: int) -> float | None:
    """Linear-interpolated percentile; None when the sample is too small to defend it."""
    if len(values) < MIN_SAMPLES.get(q, 1):
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q / 100
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def ttft(r: RequestRecord) -> float | None:
    if r.first_content is None or r.submitted is None:
        return None
    return r.first_content - r.submitted


def e2e(r: RequestRecord) -> float | None:
    return None if r.submitted is None else r.done - r.submitted


def tpot(r: RequestRecord) -> float | None:
    """(last content - first content) / (output tokens - 1); undefined below two tokens."""
    if r.first_content is None or r.last_content is None or (r.completion_tokens or 0) < 2:
        return None
    assert r.completion_tokens is not None
    return (r.last_content - r.first_content) / (r.completion_tokens - 1)


def record_problems(r: RequestRecord) -> list[str]:
    """Why a completed record cannot be shown to meet any latency target."""
    if r.status != "completed":
        return []
    problems = []
    if r.submitted is None or r.first_content is None:
        problems.append("missing submit or first-content time")
    if not r.completion_tokens or r.completion_tokens < 1:
        problems.append("missing output token count")
    elif r.completion_tokens > 1 and r.last_content is None:
        problems.append("missing last-content time")
    times = [t for t in (r.submitted, r.first_content, r.last_content, r.done) if t is not None]
    if times != sorted(times):
        problems.append("events out of order")
    return problems


def is_good(r: RequestRecord, slo: SLO, version: int = METRIC_VERSION) -> bool:
    """Completed and within every applicable target. TPOT does not apply to 1-token output.

    Version 1 (runs before 2026-12-25) let a record with a missing token count pass the TPOT
    target. Version 2 rejects any record with `record_problems`.
    """
    first, total, per_token = ttft(r), e2e(r), tpot(r)
    if r.status != "completed" or first is None or total is None:
        return False
    if version >= 2 and record_problems(r):
        return False
    if first > slo.ttft_seconds or total > slo.e2e_seconds:
        return False
    return per_token is None or per_token <= slo.tpot_seconds


def summarize(
    records: Sequence[RequestRecord], slo: SLO, version: int = METRIC_VERSION
) -> dict[str, Any]:
    offered = len(records)
    counts = {s: sum(r.status == s for r in records) for s in STATUSES}
    completed = [r for r in records if r.status == "completed"]
    good = sum(is_good(r, slo, version) for r in records)
    # Wall time runs from the first scheduled arrival to the last outcome, so drain counts.
    wall = max((r.done for r in records), default=0.0) - min(
        (r.scheduled for r in records), default=0.0
    )
    tokens = sum(r.completion_tokens or 0 for r in completed)

    def dist(values: list[float | None]) -> dict[str, Any]:
        present = [v for v in values if v is not None]
        out: dict[str, Any] = {"n": len(present)}
        for q in (50, 95, 99):
            out[f"p{q}"] = percentile(present, q)
        return out

    lags = [r.submitted - r.scheduled for r in records if r.submitted is not None]
    return {
        "offered": offered,
        **counts,
        "good": good,
        "invalid_records": sum(bool(record_problems(r)) for r in records),
        "good_share": good / offered if offered else 0.0,
        "rejection_rate": counts["rejected"] / offered if offered else 0.0,
        "error_rate": (offered - counts["completed"]) / offered if offered else 0.0,
        "wall_seconds": wall,
        "goodput_rps": good / wall if wall > 0 else 0.0,
        "completed_rps": counts["completed"] / wall if wall > 0 else 0.0,
        "output_tokens_per_s": tokens / wall if wall > 0 else 0.0,
        "ttft": dist([ttft(r) for r in completed]),
        "tpot": dist([tpot(r) for r in completed]),
        "e2e": dist([e2e(r) for r in completed]),
        "queue_wait": dist([r.queue_wait for r in completed]),
        "inter_chunk": dist([g for r in completed for g in r.chunk_gaps]),
        "schedule_lag": dist(list(lags)),
        "prompt_tokens_mean": (
            sum(r.prompt_tokens or 0 for r in completed) / len(completed) if completed else None
        ),
        "completion_tokens_mean": tokens / len(completed) if completed else None,
        "stopped_early": sum(r.finish_reason == "stop" for r in completed),
    }
