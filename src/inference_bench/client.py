"""Minimal streaming client with client-side timing. Used by the CLI and the load generator."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Callable
from typing import Any

import httpx

from .bench.records import RequestRecord
from .sse import DONE, SSEDecoder

REJECT_CODES = {"queue_full", "exceeds_token_budget", "queue_timeout"}
TIMEOUT_CODES = {"deadline_exceeded", "upstream_timeout"}


def classify_error(status: int, code: str) -> str:
    if code in TIMEOUT_CODES:
        return "timeout"
    if code in REJECT_CODES or status in (400, 413, 429):
        return "rejected"
    return "failed"


async def stream_chat(
    client: httpx.AsyncClient,
    body: dict[str, Any],
    record: RequestRecord,
    clock: Callable[[], float] = time.perf_counter,
    timeout: float = 120.0,
    on_text: Callable[[str], None] | None = None,
    keep_text: bool = False,
) -> RequestRecord:
    """Send one request, never retrying, and fill `record` with what the client observed."""
    decoder = SSEDecoder()
    pieces: list[str] = []
    record.submitted = clock()
    try:
        async with asyncio.timeout(timeout):
            async with client.stream("POST", "/v1/chat/completions", json=body) as response:
                record.http_status = response.status_code
                if wait := response.headers.get("x-queue-wait-ms"):
                    record.queue_wait = float(wait) / 1000
                if response.status_code != 200:
                    raw = await response.aread()
                    try:
                        error = json.loads(raw).get("error", {})
                        code = str(error.get("code", ""))
                    except (ValueError, AttributeError):
                        code = ""
                    record.error = code or f"http_{response.status_code}"
                    record.status = classify_error(response.status_code, code)
                    return record
                done = False
                async for chunk in response.aiter_bytes():
                    now = clock()
                    for data in decoder.feed(chunk):
                        if data == DONE:
                            done = True
                            continue
                        payload = json.loads(data)
                        if "error" in payload:
                            record.error = str(payload["error"].get("code", "stream_error"))
                            record.status = classify_error(200, record.error)
                            return record
                        if usage := payload.get("usage"):
                            record.prompt_tokens = usage.get("prompt_tokens", record.prompt_tokens)
                            record.completion_tokens = usage.get(
                                "completion_tokens", record.completion_tokens
                            )
                        for choice in payload.get("choices", []):
                            record.finish_reason = (
                                choice.get("finish_reason") or record.finish_reason
                            )
                            text = choice.get("delta", {}).get("content")
                            if not text:
                                continue
                            if record.first_content is None:
                                record.first_content = now
                            elif record.last_content is not None:
                                record.chunk_gaps.append(round(now - record.last_content, 6))
                            record.last_content = now
                            pieces.append(text)
                            if on_text:
                                on_text(text)
                if done and record.finish_reason:
                    record.status = "completed"
                else:
                    record.status, record.error = "failed", "stream_truncated"
    except (TimeoutError, httpx.TimeoutException):
        record.status, record.error = "timeout", "client_timeout"
    except asyncio.CancelledError:
        record.status = "cancelled"
        raise
    except (httpx.HTTPError, ValueError) as exc:
        record.status, record.error = "failed", type(exc).__name__
    finally:
        record.done = clock()
        if keep_text:
            record.text = "".join(pieces)
    return record
