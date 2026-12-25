"""Metric definitions (see docs/METHODOLOGY.md). Pure functions of request records."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from ..config import SLO
from .records import STATUSES, RequestRecord

MIN_SAMPLES = {50: 1, 95: 20, 99: 100}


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


def is_good(r: RequestRecord, slo: SLO) -> bool:
    """Completed and within every applicable target. TPOT does not apply to 1-token output."""
    first, total, per_token = ttft(r), e2e(r), tpot(r)
    if r.status != "completed" or first is None or total is None:
        return False
    if first > slo.ttft_seconds or total > slo.e2e_seconds:
        return False
    return per_token is None or per_token <= slo.tpot_seconds


def summarize(records: Sequence[RequestRecord], slo: SLO) -> dict[str, Any]:
    offered = len(records)
    counts = {s: sum(r.status == s for r in records) for s in STATUSES}
    completed = [r for r in records if r.status == "completed"]
    good = sum(is_good(r, slo) for r in records)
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
