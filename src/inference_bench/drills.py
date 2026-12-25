"""Failure drills against a real HTTP server on localhost, with simulated or real backends."""

from __future__ import annotations

import asyncio
import json
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx
import uvicorn

from .bench.records import RequestRecord
from .client import stream_chat
from .config import GatewayConfig
from .engines.base import Engine
from .engines.fixture import FixtureEngine
from .gateway import GatewayState, create_app


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@asynccontextmanager
async def serving(config: GatewayConfig, engine: Engine) -> AsyncIterator[tuple[str, GatewayState]]:
    app = create_app(config, engine)
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    task = asyncio.create_task(server.serve())
    while not server.started:
        if task.done():
            raise RuntimeError("gateway failed to start")
        await asyncio.sleep(0.01)
    try:
        yield f"http://127.0.0.1:{port}", app.state.gateway
    finally:
        server.should_exit = True
        await task


def body(model: str, max_tokens: int = 8, text: str = "drill request") -> dict[str, Any]:
    return {
        "model": model,
        "messages": [{"role": "user", "content": text}],
        "max_tokens": max_tokens,
        "stream": True,
    }


async def send(client: httpx.AsyncClient, payload: dict[str, Any]) -> RequestRecord:
    return await stream_chat(client, payload, RequestRecord("drill"), timeout=60)


async def disconnect_after_first_content(
    client: httpx.AsyncClient, payload: dict[str, Any]
) -> bool:
    async with client.stream("POST", "/v1/chat/completions", json=payload) as response:
        async for line in response.aiter_lines():
            if '"content"' in line:
                return True
    return False


async def drained(state: GatewayState, timeout: float = 30.0) -> bool:
    for _ in range(int(timeout / 0.02)):
        a = state.admission
        if a.active == 0 and a.queued == 0 and a.reserved_tokens == 0:
            return True
        await asyncio.sleep(0.02)
    return False


async def run_fixture_drills() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    config = GatewayConfig(
        max_active=2, max_queue=2, deadline_seconds=2.0, policy="token", token_budget=200
    )
    engine = FixtureEngine(first_delay=0.05, token_delay=0.01)

    def check(name: str, ok: bool, **evidence: Any) -> None:
        results.append({"drill": name, "passed": bool(ok), "evidence": evidence})

    async with serving(config, engine) as (url, state):
        async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=30) as client:

            async def recovered() -> bool:
                clean = await drained(state)
                follow = await send(client, body(config.model_name))
                # [DONE] reaches the client before the gateway releases the request, so wait again.
                released = await drained(state)
                return clean and follow.status == "completed" and released and engine.active == 0

            engine.available = False
            record = await send(client, body(config.model_name))
            ready = (await client.get("/health/ready")).status_code
            engine.available = True
            check(
                "unavailable_backend",
                record.http_status == 503 and ready == 503 and await recovered(),
                status=record.http_status,
                ready=ready,
                error=record.error,
            )

            engine.first_delay = 5.0
            record = await send(client, body(config.model_name))
            engine.first_delay = 0.05
            check(
                "slow_upstream_deadline",
                record.status == "timeout"
                and record.error == "deadline_exceeded"
                and await recovered(),
                error=record.error,
                http_status=record.http_status,
            )

            engine.fail_after = 3
            record = await send(client, body(config.model_name))
            engine.fail_after = None
            check(
                "mid_stream_failure",
                record.status == "failed"
                and record.error == "upstream_failed"
                and await recovered(),
                error=record.error,
            )

            engine.token_delay = 0.05
            got = await disconnect_after_first_content(client, body(config.model_name, 100))
            stopped = await drained(state, 3.0)
            engine.token_delay = 0.01
            cancelled = state.metrics.requests.labels("cancelled")._value.get()
            check(
                "mid_stream_disconnect",
                got and stopped and engine.active == 0 and cancelled >= 1 and await recovered(),
                engine_active=engine.active,
                cancelled_total=cancelled,
            )

            engine.token_delay = 0.02
            burst = await asyncio.gather(
                *(send(client, body(config.model_name, 20)) for _ in range(10))
            )
            engine.token_delay = 0.01
            statuses = [r.status for r in burst]
            check(
                "saturation",
                statuses.count("completed") == 4
                and sum(r.http_status == 429 for r in burst) == 6
                and await recovered(),
                completed=statuses.count("completed"),
                rejected=statuses.count("rejected"),
            )
    return results


def main() -> int:
    results = asyncio.run(run_fixture_drills())
    print("FIXTURE DRILLS (simulated backend, real HTTP)")
    print(json.dumps(results, indent=2))
    return 0 if all(r["passed"] for r in results) else 1
