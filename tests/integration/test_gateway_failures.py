"""Unexpected backend errors and cancellation must end explicitly and free capacity once."""

import asyncio
from collections.abc import AsyncIterator

import httpx

from inference_bench.config import MODEL_ID, SLO, GatewayConfig
from inference_bench.drills import body, drained, send, serving
from inference_bench.engines.base import GenerationParams, StreamEvent
from inference_bench.engines.fixture import FixtureEngine, FixtureStream


class BrokenStream(FixtureStream):
    async def __aiter__(self) -> AsyncIterator[StreamEvent]:
        yield StreamEvent(text="tok ", completion_tokens=1)
        raise RuntimeError("a bug, not a declared engine error")


class BrokenEngine(FixtureEngine):
    stage = "stream"

    async def open(self, params: GenerationParams) -> FixtureStream:
        if self.stage == "open":
            raise RuntimeError("a bug while opening")
        return BrokenStream(self, params) if self.stage == "stream" else await super().open(params)


class NoCountStream(FixtureStream):
    async def __aiter__(self) -> AsyncIterator[StreamEvent]:
        yield StreamEvent(text="tok ")
        yield StreamEvent(finish_reason="stop")


class NoCountEngine(FixtureEngine):
    async def open(self, params: GenerationParams) -> FixtureStream:
        return NoCountStream(self, params)


def client_for(url: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=url, trust_env=False, timeout=20)


def count(state, outcome: str) -> float:
    return state.metrics.requests.labels(outcome)._value.get()


async def test_unexpected_error_mid_stream_is_explicit_and_not_called_cancelled() -> None:
    engine = BrokenEngine()
    async with serving(GatewayConfig(max_active=1), engine) as (url, state):
        async with client_for(url) as client:
            record = await send(client, body(MODEL_ID))
            assert (record.status, record.error) == ("failed", "internal_error")
            assert await drained(state, 3.0) and engine.active == 0
            assert count(state, "internal_error") == 1 and count(state, "cancelled") == 0
            engine.stage = "ok"
            assert (await send(client, body(MODEL_ID))).status == "completed"


async def test_unexpected_error_at_open_is_counted_and_releases_the_permit() -> None:
    engine = BrokenEngine()
    engine.stage = "open"
    async with serving(GatewayConfig(max_active=1), engine) as (url, state):
        async with client_for(url) as client:
            record = await send(client, body(MODEL_ID))
            assert (record.http_status, record.error) == (500, "internal_error")
            assert await drained(state, 3.0) and count(state, "internal_error") == 1
            engine.stage = "ok"
            assert (await send(client, body(MODEL_ID))).status == "completed"


async def test_goodput_counter_needs_a_token_count() -> None:
    slo = SLO(ttft_seconds=5.0, tpot_seconds=1.0, e2e_seconds=10.0)
    engine = NoCountEngine()
    async with serving(GatewayConfig(), engine) as (url, state):
        state.slo = slo
        async with client_for(url) as client:
            await send(client, body(MODEL_ID))
            assert await drained(state, 3.0)
    assert state.metrics.good._value.get() == 0


async def test_cancelled_cleanup_still_releases_the_permit() -> None:
    """Server shutdown can cancel a response while its cleanup is waiting."""
    from inference_bench.admission import AdmissionController
    from inference_bench.gateway import StreamingGeneration

    class SlowClose(FixtureStream):
        async def aclose(self) -> None:
            await asyncio.sleep(5)

    admission = AdmissionController("count", 1, 100, 1)
    permit = await admission.acquire(1, 1.0)
    state = type("S", (), {"finish": lambda *a: None})()
    stream = SlowClose(FixtureEngine(), GenerationParams([], 1, 0.0, 1.0, None, False))
    response = StreamingGeneration(state, stream, permit, None, "t", 0.0)  # type: ignore[arg-type]

    async def nothing(_: object) -> None:
        return None

    async def disconnected() -> dict[str, str]:
        return {"type": "http.disconnect"}

    async def produce(_: object) -> None:
        await asyncio.sleep(10)

    response._produce = produce  # type: ignore[method-assign]
    task = asyncio.create_task(response({}, disconnected, nothing))  # type: ignore[arg-type]
    await asyncio.sleep(0.05)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    assert admission.active == 0
