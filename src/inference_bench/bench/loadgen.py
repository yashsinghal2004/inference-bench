"""Closed-loop and open-loop load generation with a bounded generator queue."""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx

from ..client import stream_chat
from .records import RequestRecord


def request_body(item: dict[str, Any], model: str, ignore_eos: bool) -> dict[str, Any]:
    body: dict[str, Any] = {
        "model": model,
        "messages": item["messages"],
        "max_tokens": item["max_tokens"],
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True, "continuous_usage_stats": True},
    }
    if ignore_eos:
        body["ignore_eos"] = True
    return body


def poisson_arrivals(rate: float, duration: float, seed: int) -> list[float]:
    """Deterministic arrival offsets for a given seed; identical across compared servers."""
    if rate <= 0 or duration <= 0:
        raise ValueError("rate and duration must be positive")
    rng = random.Random(seed)
    offsets: list[float] = []
    at = rng.expovariate(rate)
    while at < duration:
        offsets.append(at)
        at += rng.expovariate(rate)
    return offsets


def _client(base_url: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=base_url,
        timeout=httpx.Timeout(300.0, connect=5.0),
        limits=httpx.Limits(max_connections=600, max_keepalive_connections=100),
        trust_env=False,
    )


async def closed_loop(
    base_url: str,
    items: list[dict[str, Any]],
    concurrency: int,
    model: str,
    ignore_eos: bool = True,
    timeout: float = 120.0,
    keep_text: bool = False,
) -> list[RequestRecord]:
    """`concurrency` workers, each sending its next request when the previous one ends."""
    start = time.perf_counter()

    def clock() -> float:
        return time.perf_counter() - start

    pending = list(enumerate(items))[::-1]
    records: list[RequestRecord] = []

    async with _client(base_url) as client:

        async def worker() -> None:
            while pending:
                index, item = pending.pop()
                record = RequestRecord(f"{item['id']}#{index}", item.get("category", ""))
                record.scheduled = clock()
                records.append(record)
                await stream_chat(
                    client,
                    request_body(item, model, ignore_eos),
                    record,
                    clock,
                    timeout,
                    keep_text=keep_text,
                )

        await asyncio.gather(*(worker() for _ in range(concurrency)))
    return records


async def open_loop(
    base_url: str,
    items: list[dict[str, Any]],
    offsets: list[float],
    model: str,
    ignore_eos: bool = True,
    timeout: float = 120.0,
    max_outstanding: int = 256,
) -> list[RequestRecord]:
    """Send on a fixed timetable regardless of completions.

    Past `max_outstanding` the request is recorded as dropped: the client, not the server,
    is then the bottleneck, and it still counts in the offered denominator.
    """
    records: list[RequestRecord] = []
    tasks: set[asyncio.Task[Any]] = set()
    async with _client(base_url) as client:
        start = time.perf_counter()

        def clock() -> float:
            return time.perf_counter() - start

        for index, offset in enumerate(offsets):
            await asyncio.sleep(max(0.0, offset - clock()))
            item = items[index % len(items)]
            record = RequestRecord(f"{item['id']}#{index}", item.get("category", ""), offset)
            records.append(record)
            if len(tasks) >= max_outstanding:
                record.status, record.error, record.done = "dropped", "generator_limit", clock()
                continue
            task = asyncio.create_task(
                stream_chat(client, request_body(item, model, ignore_eos), record, clock, timeout)
            )
            tasks.add(task)
            task.add_done_callback(tasks.discard)
        if tasks:
            await asyncio.gather(*tasks)
    return records
