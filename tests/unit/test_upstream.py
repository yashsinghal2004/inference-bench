import json

import httpx
import pytest

from inference_bench.engines.base import EngineError, GenerationParams, StreamEvent
from inference_bench.engines.vllm_upstream import VLLMEngine
from inference_bench.sse import encode_event

PARAMS = GenerationParams([{"role": "user", "content": "hi"}], max_tokens=4)


def delta(content: str | None = None, finish: str | None = None, **extra: object) -> bytes:
    body = {"role": "assistant"} if content is None and not finish else {"content": content or ""}
    return encode_event({"choices": [{"delta": body, "finish_reason": finish}], **extra})


class Chunks(httpx.AsyncByteStream):
    def __init__(self, wire: bytes, size: int = 3) -> None:
        self.wire, self.size, self.closed = wire, size, False

    async def __aiter__(self):
        for i in range(0, len(self.wire), self.size):
            yield self.wire[i : i + self.size]

    async def aclose(self) -> None:
        self.closed = True


def engine(handler) -> VLLMEngine:
    return VLLMEngine("http://vllm", "m", "", httpx.MockTransport(handler), tokenizer=object())


async def collect(wire: bytes) -> tuple[list[StreamEvent], Chunks]:
    chunks = Chunks(wire)
    stream = await engine(lambda _: httpx.Response(200, stream=chunks)).open(PARAMS)
    try:
        return [e async for e in stream], chunks
    finally:
        await stream.aclose()


async def test_fragmented_stream_skips_role_delta_and_reports_usage() -> None:
    usage = {"prompt_tokens": 9, "completion_tokens": 2}
    wire = (
        delta()
        + delta("né", usage={"completion_tokens": 1})
        + delta("🚀", "length")
        + encode_event({"choices": [], "usage": usage})
        + encode_event("[DONE]")
    )
    events, chunks = await collect(wire)
    assert [e.text for e in events] == ["né", "🚀", ""]
    assert events[-1] == StreamEvent("", "length", 9, 2)
    assert chunks.closed


@pytest.mark.parametrize(
    ("wire", "code"),
    [
        (delta("a"), "upstream_truncated"),
        (delta("a", "stop"), "upstream_truncated"),
        (b"data: {not json\n\n", "upstream_malformed"),
        (encode_event({"error": {"message": "boom"}}), "upstream_failed"),
    ],
)
async def test_bad_streams_raise(wire: bytes, code: str) -> None:
    with pytest.raises(EngineError) as error:
        await collect(wire)
    assert error.value.code == code


@pytest.mark.parametrize(("status", "reported"), [(500, 502), (503, 503), (400, 502)])
async def test_error_status_is_mapped_and_not_retried(status: int, reported: int) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(status)

    with pytest.raises(EngineError) as error:
        await engine(handler).open(PARAMS)
    assert error.value.status == reported and len(calls) == 1


async def test_connect_failure_is_503_and_not_retried() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(EngineError) as error:
        await engine(handler).open(PARAMS)
    assert (error.value.status, calls) == (503, 1)
    assert not await engine(handler).ready()
