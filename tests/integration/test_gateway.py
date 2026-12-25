"""Real HTTP on localhost with the simulated backend."""

import asyncio
from contextlib import asynccontextmanager

import httpx
import pytest

from inference_bench.bench.records import RequestRecord
from inference_bench.config import MODEL_ID, SLO, GatewayConfig
from inference_bench.drills import (
    body,
    disconnect_after_first_content,
    drained,
    run_fixture_drills,
    send,
    serving,
)
from inference_bench.engines.fixture import FixtureEngine


@asynccontextmanager
async def gateway(engine: FixtureEngine | None = None, **config: object):
    engine = engine or FixtureEngine(first_delay=0.01, token_delay=0.005)
    async with serving(GatewayConfig(**config), engine) as (url, state):  # type: ignore[arg-type]
        async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=20) as client:
            yield client, state, engine
        assert await drained(state, 5.0), "permits or queue entries leaked"
    assert engine.active == 0, "engine streams leaked"


async def test_stream_framing_and_headers() -> None:
    async with gateway() as (client, _, _):
        async with client.stream("POST", "/v1/chat/completions", json=body(MODEL_ID, 3)) as r:
            text = "".join([part async for part in r.aiter_text()])
    assert r.status_code == 200 and r.headers["x-trace-id"]
    events = [e for e in text.split("\n\n") if e]
    assert '"role": "assistant"' in events[0]
    assert '"finish_reason": "length"' in text and events[-1] == "data: [DONE]"


@pytest.mark.parametrize(
    ("patch", "status", "code"),
    [
        ({"messages": []}, 400, "invalid_request"),
        ({"n": 2}, 400, "invalid_request"),
        ({"stream": False}, 400, "invalid_request"),
        ({"max_tokens": 0}, 400, "invalid_request"),
        ({"max_tokens": 9999}, 400, "output_too_long"),
        ({"model": "other"}, 404, "model_not_found"),
        ({"messages": [{"role": "user", "content": "w " * 2000}]}, 400, "input_too_long"),
        ({"messages": [{"role": "user", "content": "w " * 40000}]}, 413, "body_too_large"),
    ],
)
async def test_invalid_requests_never_reach_the_engine(patch: dict, status: int, code: str) -> None:
    async with gateway() as (client, _, engine):
        response = await client.post("/v1/chat/completions", json=body(MODEL_ID) | patch)
        assert (response.status_code, response.json()["error"]["code"]) == (status, code)
        assert engine.opened == 0


async def test_queue_wait_counts_against_the_deadline() -> None:
    engine = FixtureEngine(first_delay=0.5, token_delay=0.0)
    async with gateway(engine, max_active=1, deadline_seconds=0.7) as (client, _, _):
        first, second = await asyncio.gather(
            send(client, body(MODEL_ID, 2)), send(client, body(MODEL_ID, 2))
        )
    assert first.status == "completed"
    assert second.status == "timeout" and second.error == "deadline_exceeded"
    assert second.queue_wait is not None and second.queue_wait > 0.4


async def test_disconnect_while_queued_frees_the_slot_without_calling_the_engine() -> None:
    engine = FixtureEngine(first_delay=0.5, token_delay=0.0)
    async with gateway(engine, max_active=1) as (client, state, _):
        running = asyncio.create_task(send(client, body(MODEL_ID, 2)))
        await asyncio.sleep(0.1)
        queued = asyncio.create_task(send(client, body(MODEL_ID, 2)))
        await asyncio.sleep(0.1)
        assert state.admission.queued == 1
        queued.cancel()
        await asyncio.sleep(0.1)
        assert state.admission.queued == 0
        assert (await running).status == "completed"
        assert engine.opened == 1


async def test_disconnect_during_prefill_releases_the_permit() -> None:
    engine = FixtureEngine(first_delay=10.0)
    async with gateway(engine, max_active=1) as (client, state, _):
        task = asyncio.create_task(send(client, body(MODEL_ID)))
        await asyncio.sleep(0.2)
        assert engine.active == 1
        task.cancel()
        assert await drained(state, 2.0) and engine.active == 0


async def test_disconnect_mid_stream_stops_generation() -> None:
    engine = FixtureEngine(token_delay=0.05)
    async with gateway(engine) as (client, state, _):
        assert await disconnect_after_first_content(client, body(MODEL_ID, 200))
        assert await drained(state, 2.0) and engine.active == 0


async def test_slo_counter_and_metrics_endpoint() -> None:
    engine = FixtureEngine(first_delay=0.0, token_delay=0.0)
    app_slo = SLO(5, 5, 5)
    from inference_bench import drills

    original = drills.create_app
    drills.create_app = lambda c, e: original(c, e, app_slo)
    try:
        async with gateway(engine) as (client, _, _):
            record = await send(client, body(MODEL_ID, 4))
            await asyncio.sleep(0.05)
            text = (await client.get("/metrics")).text
    finally:
        drills.create_app = original
    assert isinstance(record, RequestRecord)
    assert "gateway_slo_good_total 1.0" in text
    assert 'gateway_requests_total{outcome="completed"} 1.0' in text
    assert "gateway_output_tokens_total 4.0" in text
    assert "drill request" not in text


async def test_all_fixture_drills_pass() -> None:
    results = await run_fixture_drills()
    assert [r["drill"] for r in results if not r["passed"]] == []
