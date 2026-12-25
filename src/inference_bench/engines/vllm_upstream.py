"""Streaming proxy to a vLLM OpenAI-compatible server. vLLM owns batching and the KV cache."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from ..sse import DONE, SSEDecoder
from ..tokenization import load_tokenizer, prompt_ids
from .base import EngineError, GenerationParams, StreamEvent


class VLLMStream:
    def __init__(self, response: httpx.Response) -> None:
        self._response = response

    async def __aiter__(self) -> AsyncIterator[StreamEvent]:
        decoder = SSEDecoder()
        finish: str | None = None
        usage: dict[str, Any] = {}
        done = False
        try:
            async for chunk in self._response.aiter_bytes():
                for data in decoder.feed(chunk):
                    if data == DONE:
                        done = True
                        continue
                    payload = json.loads(data)
                    if "error" in payload:
                        raise EngineError("vLLM reported a stream error", code="upstream_failed")
                    usage = payload.get("usage") or usage
                    for choice in payload.get("choices", []):
                        finish = choice.get("finish_reason") or finish
                        text = choice.get("delta", {}).get("content") or ""
                        if text:  # role-only and empty deltas are not content
                            yield StreamEvent(
                                text=text, completion_tokens=usage.get("completion_tokens")
                            )
        except httpx.TimeoutException as exc:
            raise EngineError("upstream timed out", 504, "upstream_timeout") from exc
        except httpx.HTTPError as exc:
            raise EngineError("upstream connection lost", code="upstream_failed") from exc
        except (ValueError, KeyError) as exc:
            raise EngineError("malformed upstream stream", code="upstream_malformed") from exc
        if not done or finish is None:
            raise EngineError("upstream stream ended early", code="upstream_truncated")
        yield StreamEvent(
            finish_reason=finish,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )

    async def aclose(self) -> None:
        # Closing the connection makes vLLM abort the request if it is still running.
        await self._response.aclose()


class VLLMEngine:
    def __init__(
        self,
        base_url: str,
        model_name: str,
        model_path: str,
        transport: httpx.AsyncBaseTransport | None = None,
        tokenizer: Any = None,
    ) -> None:
        self.name = "vllm"
        self.model_name = model_name
        self.tokenizer = tokenizer or load_tokenizer(model_path)
        self.client = httpx.AsyncClient(
            base_url=base_url,
            transport=transport,
            timeout=httpx.Timeout(120.0, connect=3.0),
            limits=httpx.Limits(max_connections=512, max_keepalive_connections=64),
            trust_env=False,
        )

    async def ready(self) -> bool:
        try:
            return (await self.client.get("/health", timeout=2.0)).status_code == 200
        except httpx.HTTPError:
            return False

    def count_tokens(self, messages: list[dict[str, str]]) -> int:
        return len(prompt_ids(self.tokenizer, messages))

    async def open(self, params: GenerationParams) -> VLLMStream:
        body: dict[str, Any] = {
            "model": self.model_name,
            "messages": params.messages,
            "max_tokens": params.max_tokens,
            "temperature": params.temperature,
            "top_p": params.top_p,
            "stream": True,
            "stream_options": {"include_usage": True, "continuous_usage_stats": True},
        }
        if params.seed is not None:
            body["seed"] = params.seed
        if params.ignore_eos:
            body["ignore_eos"] = True
        request = self.client.build_request("POST", "/v1/chat/completions", json=body)
        try:
            # Exactly one attempt: a retry could generate the same answer twice.
            response = await self.client.send(request, stream=True)
        except httpx.TimeoutException as exc:
            raise EngineError("upstream timed out", 504, "upstream_timeout") from exc
        except httpx.HTTPError as exc:
            raise EngineError("backend unavailable", 503, "backend_unavailable") from exc
        if response.status_code != 200:
            await response.aclose()
            status = 503 if response.status_code == 503 else 502
            raise EngineError(f"vLLM returned {response.status_code}", status)
        return VLLMStream(response)

    async def close(self) -> None:
        await self.client.aclose()
