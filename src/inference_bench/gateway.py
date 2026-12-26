"""Admission-controlled streaming gateway (documented subset of /v1/chat/completions)."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.types import Receive, Scope, Send

from .admission import AdmissionController, AdmissionError, Permit
from .config import SLO, GatewayConfig
from .engines.base import Engine, EngineError, EngineStream, GenerationParams
from .observability import Metrics
from .sse import DONE, encode_event

log = logging.getLogger("inference_bench.gateway")


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    """Only supported options are accepted; anything else is a 400, not silently ignored."""

    model_config = ConfigDict(extra="forbid")
    model: str
    messages: list[Message] = Field(min_length=1, max_length=64)
    max_tokens: int = Field(default=64, ge=1)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, gt=0.0, le=1.0)
    seed: int | None = None
    ignore_eos: bool = False
    stream: Literal[True] = True
    stream_options: dict[str, bool] | None = None


def error_response(status: int, code: str, message: str, trace_id: str) -> JSONResponse:
    headers = {"x-trace-id": trace_id}
    if status in (429, 503):
        headers["retry-after"] = "1"
    return JSONResponse(
        {"error": {"code": code, "message": message}}, status_code=status, headers=headers
    )


class GatewayState:
    def __init__(self, config: GatewayConfig, engine: Engine, slo: SLO | None) -> None:
        self.config = config
        self.engine = engine
        self.slo = slo
        self.metrics = Metrics()
        self.admission = AdmissionController(
            config.policy,
            config.max_active,
            config.token_budget,
            config.max_queue,
            config.aging_seconds,
        )
        m = self.metrics
        m.active.set_function(lambda: self.admission.active)
        m.queued.set_function(lambda: self.admission.queued)
        m.reserved.set_function(lambda: self.admission.reserved_tokens)

    def finish(self, outcome: str, trace_id: str, arrival: float) -> None:
        elapsed = time.monotonic() - arrival
        self.metrics.requests.labels(outcome).inc()
        log.info("trace=%s outcome=%s seconds=%.3f", trace_id, outcome, elapsed)


class StreamingGeneration(Response):
    """Relays one admitted generation and owns its cleanup.

    The producer races a disconnect listener. Whatever ends the request, the engine stream is
    closed (work stopped) before the admission permit is released.
    """

    def __init__(
        self,
        state: GatewayState,
        stream: EngineStream,
        permit: Permit,
        request: ChatRequest,
        trace_id: str,
        arrival: float,
    ) -> None:
        self.state = state
        self.stream = stream
        self.permit = permit
        self.request = request
        self.trace_id = trace_id
        self.arrival = arrival
        self.outcome = "cancelled"
        self.status_code = 200
        self.background = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        producer = asyncio.create_task(self._produce(send))
        listener = asyncio.create_task(wait_for_disconnect(receive))
        try:
            await asyncio.wait({producer, listener}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in (producer, listener):
                task.cancel()
            await asyncio.gather(producer, listener, return_exceptions=True)
            try:
                await self.stream.aclose()
            finally:
                self.permit.release()
                self.state.finish(self.outcome, self.trace_id, self.arrival)

    async def _produce(self, send: Send) -> None:
        state = self.state
        headers = [
            (b"content-type", b"text/event-stream; charset=utf-8"),
            (b"cache-control", b"no-cache"),
            (b"x-trace-id", self.trace_id.encode()),
            (b"x-queue-wait-ms", f"{self.permit.queue_wait * 1000:.3f}".encode()),
            (b"x-backend", state.engine.name.encode()),
        ]
        await send({"type": "http.response.start", "status": 200, "headers": headers})

        async def emit(payload: dict[str, Any] | str, more: bool = True) -> None:
            await send(
                {"type": "http.response.body", "body": encode_event(payload), "more_body": more}
            )

        def chunk(delta: dict[str, str], finish: str | None = None) -> dict[str, Any]:
            return {
                "id": self.trace_id,
                "object": "chat.completion.chunk",
                "model": self.request.model,
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
            }

        deadline = self.arrival + state.config.deadline_seconds
        first_at: float | None = None
        try:
            await emit(chunk({"role": "assistant"}))
            async with asyncio.timeout(max(0.0, deadline - time.monotonic())):
                async for event in self.stream:
                    if event.text:
                        if first_at is None:
                            first_at = time.monotonic()
                            state.metrics.ttft.observe(first_at - self.arrival)
                        payload = chunk({"content": event.text})
                        if event.completion_tokens is not None:
                            payload["usage"] = {"completion_tokens": event.completion_tokens}
                        await emit(payload)
                    if event.finish_reason:
                        await emit(chunk({}, event.finish_reason))
                        usage = {
                            "prompt_tokens": event.prompt_tokens,
                            "completion_tokens": event.completion_tokens,
                        }
                        await emit({"id": self.trace_id, "choices": [], "usage": usage})
                        self._record_success(first_at, event.completion_tokens)
            await emit(DONE, more=False)
        except TimeoutError:
            await self._fail(emit, "deadline_exceeded", "deadline exceeded mid-stream")
        except EngineError as exc:
            await self._fail(emit, exc.code, str(exc))
        except OSError:
            pass  # the client connection is gone; the outcome stays "cancelled"
        except Exception:
            log.exception("trace=%s unexpected error mid-stream", self.trace_id)
            await self._fail(emit, "internal_error", "internal error")

    def _record_success(self, first_at: float | None, tokens: int | None) -> None:
        self.outcome = "completed"
        state = self.state
        now = time.monotonic()
        e2e = now - self.arrival
        state.metrics.e2e.observe(e2e)
        state.metrics.tokens.inc(tokens or 0)
        slo = state.slo
        # Without a token count, TPOT is unknown, so the target cannot be shown to be met.
        if slo and first_at is not None and tokens:
            tpot = (now - first_at) / (tokens - 1) if tokens > 1 else 0.0
            ttft = first_at - self.arrival
            if ttft <= slo.ttft_seconds and tpot <= slo.tpot_seconds and e2e <= slo.e2e_seconds:
                state.metrics.good.inc()

    async def _fail(self, emit: Any, code: str, message: str) -> None:
        """Mid-stream failures are explicit: an error event and no [DONE]."""
        self.outcome = code
        await emit({"error": {"code": code, "message": message}}, False)


async def wait_for_disconnect(receive: Receive) -> None:
    while (await receive())["type"] != "http.disconnect":
        pass


async def unless_disconnected(request: Request, work: asyncio.Task[Any]) -> bool:
    """Await `work` unless the client leaves first. Returns False on disconnect."""
    listener = asyncio.create_task(wait_for_disconnect(request.receive))
    try:
        await asyncio.wait({work, listener}, return_when=asyncio.FIRST_COMPLETED)
    finally:
        listener.cancel()
        if not work.done():
            work.cancel()
        await asyncio.gather(listener, work, return_exceptions=True)
    return not work.cancelled()


def create_app(config: GatewayConfig, engine: Engine, slo: SLO | None = None) -> FastAPI:
    state = GatewayState(config, engine, slo)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.close()

    app = FastAPI(title="inference-bench gateway", version="0.1.0", lifespan=lifespan)
    app.state.gateway = state

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "live"}

    @app.get("/health/ready")
    async def ready() -> JSONResponse:
        ok = await engine.ready()
        body = {"status": "ready" if ok else "unavailable", "backend": engine.name}
        return JSONResponse(body, status_code=200 if ok else 503)

    @app.get("/metrics")
    async def metrics() -> Response:
        return Response(generate_latest(state.metrics.registry), media_type=CONTENT_TYPE_LATEST)

    @app.post("/v1/chat/completions")
    async def chat(request: Request) -> Response:
        arrival = time.monotonic()
        trace_id = uuid.uuid4().hex

        def reject(status: int, code: str, message: str) -> JSONResponse:
            state.finish(code, trace_id, arrival)
            return error_response(status, code, message, trace_id)

        raw = bytearray()
        async for part in request.stream():
            raw += part
            if len(raw) > config.max_body_bytes:
                return reject(413, "body_too_large", "request body is too large")
        try:
            body = ChatRequest.model_validate_json(bytes(raw))
        except ValidationError as exc:
            fields = sorted({".".join(str(p) for p in e["loc"]) or "body" for e in exc.errors()})
            return reject(400, "invalid_request", f"invalid fields: {', '.join(fields)}")
        if body.model != config.model_name:
            return reject(404, "model_not_found", "unknown model")
        messages = [m.model_dump() for m in body.messages]
        prompt_tokens = engine.count_tokens(messages)
        if prompt_tokens > config.max_input_tokens:
            return reject(400, "input_too_long", f"prompt is {prompt_tokens} tokens")
        if body.max_tokens > config.max_output_tokens:
            return reject(400, "output_too_long", "max_tokens is above the limit")
        cost = prompt_tokens + body.max_tokens
        if cost > config.context_limit:
            return reject(400, "context_exceeded", f"needs {cost} tokens of context")

        remaining = config.deadline_seconds - (time.monotonic() - arrival)
        acquiring = asyncio.create_task(state.admission.acquire(cost, remaining))
        if not await unless_disconnected(request, acquiring):
            state.finish("cancelled_in_queue", trace_id, arrival)
            return Response(status_code=499)
        try:
            permit = acquiring.result()
        except AdmissionError as exc:
            return reject(exc.status, exc.code, str(exc))
        state.metrics.queue_wait.observe(permit.queue_wait)

        params = GenerationParams(
            messages, body.max_tokens, body.temperature, body.top_p, body.seed, body.ignore_eos
        )
        handed_off = False
        try:
            remaining = config.deadline_seconds - (time.monotonic() - arrival)
            async with asyncio.timeout(max(0.0, remaining)):
                stream = await engine.open(params)
            handed_off = True
        except TimeoutError:
            return reject(504, "upstream_timeout", "backend did not accept within the deadline")
        except EngineError as exc:
            return reject(exc.status, exc.code, str(exc))
        except Exception:
            log.exception("trace=%s unexpected error opening the stream", trace_id)
            return reject(500, "internal_error", "internal error")
        finally:
            if not handed_off:
                permit.release()
        return StreamingGeneration(state, stream, permit, body, trace_id, arrival)

    return app
