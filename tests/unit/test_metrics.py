"""Hand-calculated expectations for every metric definition."""

import pytest

from inference_bench.bench.records import RequestRecord, read_records, write_records
from inference_bench.bench.stats import is_good, percentile, summarize, tpot
from inference_bench.config import SLO

SLO_ = SLO(ttft_seconds=1.0, tpot_seconds=0.1, e2e_seconds=5.0)


def rec(
    status: str = "completed",
    submitted: float | None = 0.0,
    first: float | None = None,
    last: float | None = None,
    done: float = 1.0,
    tokens: int | None = None,
    scheduled: float = 0.0,
    **kw: object,
) -> RequestRecord:
    return RequestRecord(
        "r", "", scheduled, submitted, first, last, done, status, completion_tokens=tokens, **kw
    )  # type: ignore[arg-type]


def test_tpot_excludes_first_token() -> None:
    assert tpot(rec(first=0.5, last=1.4, tokens=10)) == pytest.approx(0.1)


def test_one_token_output_has_no_tpot_but_can_be_good() -> None:
    one = rec(first=0.2, last=0.2, done=0.3, tokens=1)
    assert tpot(one) is None and is_good(one, SLO_)


def test_partial_failed_stream_is_never_good() -> None:
    partial = rec("failed", first=0.1, last=0.2, done=0.3, tokens=3)
    assert not is_good(partial, SLO_)


@pytest.mark.parametrize("bad", [dict(first=1.5, last=1.5), dict(first=0.1, done=6.0)])
def test_each_latency_target_is_enforced(bad: dict) -> None:
    values = {"first": 0.1, "last": 0.2, "done": 1.0, "tokens": 2} | bad
    values["last"] = max(values["first"], values["last"])
    assert not is_good(rec(**values), SLO_)


def test_mixed_outcomes_use_every_offered_request_in_the_denominator() -> None:
    records = [
        rec(first=0.5, last=0.9, done=1.0, tokens=5, queue_wait=0.2),  # good
        rec(scheduled=1.0, submitted=1.0, first=3.0, last=3.4, done=4.0, tokens=5),  # late
        rec("rejected", scheduled=2.0, submitted=2.0, done=2.0),
        rec("cancelled", scheduled=2.0, submitted=2.0, done=2.5),
        rec("failed", scheduled=3.0, submitted=3.0, first=3.1, last=3.2, done=3.3, tokens=2),
        rec("timeout", scheduled=4.0, submitted=4.0, done=10.0),
        rec("dropped", scheduled=5.0, submitted=None, done=5.0),
    ]
    s = summarize(records, SLO_)
    assert (s["offered"], s["completed"], s["good"]) == (7, 2, 1)
    assert s["wall_seconds"] == 10.0  # includes the drain of the slowest request
    assert s["goodput_rps"] == pytest.approx(0.1)
    assert s["completed_rps"] == pytest.approx(0.2)
    assert s["output_tokens_per_s"] == pytest.approx(1.0)  # completed only: 10 tokens / 10 s
    assert s["good_share"] == pytest.approx(1 / 7)
    assert s["rejection_rate"] == pytest.approx(1 / 7)
    assert s["error_rate"] == pytest.approx(5 / 7)
    assert s["ttft"]["n"] == 2 and s["ttft"]["p50"] == pytest.approx(1.25)
    assert s["queue_wait"] == {"n": 1, "p50": 0.2, "p95": None, "p99": None}


def test_queue_delay_is_part_of_ttft() -> None:
    delayed = rec(submitted=0.0, first=1.2, last=1.2, done=1.3, tokens=1, queue_wait=1.1)
    assert not is_good(delayed, SLO_)


def test_percentiles_are_omitted_for_small_samples() -> None:
    values = [float(i) for i in range(1, 101)]
    assert percentile(values, 50) == pytest.approx(50.5)
    assert percentile(values, 99) == pytest.approx(99.01)
    assert percentile(values[:99], 99) is None and percentile(values[:19], 95) is None
    assert percentile([], 50) is None


def test_records_round_trip(tmp_path) -> None:
    original = [rec(first=0.1, last=0.2, tokens=2, chunk_gaps=[0.1])]
    write_records(tmp_path / "r.jsonl", original)
    assert read_records(tmp_path / "r.jsonl") == original
