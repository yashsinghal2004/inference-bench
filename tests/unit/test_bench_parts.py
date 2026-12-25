import pytest

from inference_bench.bench import quality
from inference_bench.bench.loadgen import poisson_arrivals
from inference_bench.client import classify_error
from inference_bench.config import GatewayConfig, load_gateway_config


def test_arrivals_are_reproducible_bounded_and_near_the_rate() -> None:
    a = poisson_arrivals(10, 100, seed=3)
    assert a == poisson_arrivals(10, 100, seed=3) != poisson_arrivals(10, 100, seed=4)
    assert a == sorted(a) and a[0] > 0 and a[-1] < 100
    assert 850 < len(a) < 1150


def test_quality_grading_is_strict() -> None:
    tasks = {t["id"]: t for t in quality.tasks()}
    assert len(tasks) == 24
    assert quality.grade(tasks["extract-0"], "Lisbon.")["exact"]
    assert not quality.grade(tasks["extract-0"], "The city is Lisbon")["exact"]
    good = '```json\n{"name": "Asha", "age": 31}\n```'
    assert quality.grade(tasks["json-0"], good) == {"id": "json-0", "parsed": True, "exact": True}
    wrong_type = quality.grade(tasks["json-0"], '{"name": "Asha", "age": "31"}')
    assert wrong_type["parsed"] and not wrong_type["exact"]
    assert not quality.grade(tasks["json-0"], 'Here: {"name": "Asha"}')["parsed"]


@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (429, "queue_full", "rejected"),
        (503, "queue_timeout", "rejected"),
        (503, "backend_unavailable", "failed"),
        (200, "deadline_exceeded", "timeout"),
        (400, "input_too_long", "rejected"),
        (502, "upstream_error", "failed"),
    ],
)
def test_error_classification(status: int, code: str, expected: str) -> None:
    assert classify_error(status, code) == expected


@pytest.mark.parametrize(
    "bad", [{"policy": "x"}, {"max_active": 0}, {"engine": "gpt"}, {"deadline_seconds": 0}]
)
def test_invalid_config_is_rejected(bad: dict) -> None:
    with pytest.raises(ValueError):
        GatewayConfig(**bad)


def test_unknown_config_key_is_rejected(tmp_path) -> None:
    path = tmp_path / "c.yaml"
    path.write_text("max_activ: 3\n")
    with pytest.raises(ValueError, match="max_activ"):
        load_gateway_config(path)


def test_latency_clock_resolves_far_below_a_token_step() -> None:
    """time.monotonic ticks every 15.6 ms on Windows, too coarse for TTFT or TPOT."""
    import inspect
    import time

    from inference_bench.client import stream_chat

    clock = inspect.signature(stream_chat).parameters["clock"].default
    assert clock is time.perf_counter
