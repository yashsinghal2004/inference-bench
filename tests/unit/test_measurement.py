"""SLO compliance must never be granted on missing or impossible timing data."""

import pytest

from inference_bench.bench.records import RequestRecord
from inference_bench.bench.stats import is_good, record_problems, summarize
from inference_bench.config import SLO

SLO_ = SLO(ttft_seconds=1.0, tpot_seconds=0.08, e2e_seconds=8.0)


def record(**changes: object) -> RequestRecord:
    fields = {
        "request_id": "a#0",
        "scheduled": 0.0,
        "submitted": 0.0,
        "first_content": 0.1,
        "last_content": 0.5,
        "done": 0.6,
        "status": "completed",
        "completion_tokens": 9,
    }
    return RequestRecord(**{**fields, **changes})  # type: ignore[arg-type]


def test_a_single_token_answer_needs_no_tpot() -> None:
    assert is_good(record(completion_tokens=1, last_content=0.1), SLO_)


@pytest.mark.parametrize(
    "changes",
    [
        {"completion_tokens": None},
        {"completion_tokens": 0},
        {"last_content": None},
        {"first_content": -0.5},
        {"last_content": 0.05},
        {"done": 0.3},
    ],
    ids=["no-count", "zero-count", "no-last", "negative-ttft", "content-order", "done-early"],
)
def test_missing_or_impossible_data_does_not_meet_the_slo(changes: dict) -> None:
    assert record_problems(record(**changes))
    assert not is_good(record(**changes), SLO_)


def test_historical_metric_version_keeps_its_meaning() -> None:
    assert is_good(record(completion_tokens=None), SLO_, version=1)
    assert summarize([record(completion_tokens=None)], SLO_, version=1)["good"] == 1
    current = summarize([record(completion_tokens=None)], SLO_)
    assert current["good"] == 0 and current["invalid_records"] == 1
