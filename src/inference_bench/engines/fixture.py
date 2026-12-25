"""Offline deterministic backend for contract tests and failure drills. NOT a model."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

from .base import EngineError, GenerationParams, StreamEvent


class FixtureStream:
    def __init__(self, engine: FixtureEngine, params: GenerationParams) -> None:
        self._engine = engine
        self._params = params
        self._closed = False
        engine.active += 1

    async def __aiter__(self) -> AsyncIterator[StreamEvent]:
        engine = self._engine
        prompt_tokens = engine.count_tokens(self._params.messages)
        await asyncio.sleep(engine.first_delay)
        for i in range(self._params.max_tokens):
            if i:
                await asyncio.sleep(engine.token_delay)
            if engine.fail_after is not None and i >= engine.fail_after:
                raise EngineError("injected mid-stream failure", code="upstream_failed")
            yield StreamEvent(text=f"tok{i} ", completion_tokens=i + 1)
        yield StreamEvent(
            finish_reason="length",
            prompt_tokens=prompt_tokens,
            completion_tokens=self._params.max_tokens,
        )

    async def aclose(self) -> None:
        if not self._closed:
            self._closed = True
            self._engine.active -= 1


class FixtureEngine:
    name = "fixture (simulated, not a model)"

    def __init__(self, first_delay: float = 0.01, token_delay: float = 0.005) -> None:
        self.first_delay = first_delay
        self.token_delay = token_delay
        self.available = True
        self.fail_after: int | None = None
        self.active = 0
        self.opened = 0

    async def ready(self) -> bool:
        return self.available

    def count_tokens(self, messages: list[dict[str, str]]) -> int:
        return sum(len(m["content"].split()) for m in messages)

    async def open(self, params: GenerationParams) -> FixtureStream:
        if not self.available:
            raise EngineError("backend unavailable", 503, "backend_unavailable")
        self.opened += 1
        return FixtureStream(self, params)

    async def close(self) -> None:
        return None
