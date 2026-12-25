"""The small contract every backend implements."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GenerationParams:
    messages: list[dict[str, str]]
    max_tokens: int
    temperature: float = 0.0
    top_p: float = 1.0
    seed: int | None = None
    ignore_eos: bool = False


@dataclass(frozen=True)
class StreamEvent:
    text: str = ""
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None  # cumulative count when the backend knows it


class EngineError(Exception):
    """Backend failure. `status` is the HTTP status the gateway should report."""

    def __init__(self, message: str, status: int = 502, code: str = "upstream_error") -> None:
        super().__init__(message)
        self.status = status
        self.code = code


class EngineStream(Protocol):
    def __aiter__(self) -> AsyncIterator[StreamEvent]: ...

    async def aclose(self) -> None:
        """Stop the underlying work. Returns only once it has stopped."""


class Engine(Protocol):
    name: str

    async def ready(self) -> bool: ...

    def count_tokens(self, messages: list[dict[str, str]]) -> int: ...

    async def open(self, params: GenerationParams) -> EngineStream: ...

    async def close(self) -> None: ...
