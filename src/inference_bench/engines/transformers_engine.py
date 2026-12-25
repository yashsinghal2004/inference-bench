"""R0 reference: a minimal single-request streaming generation loop. No batching by design."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from ..tokenization import load_tokenizer, prompt_ids
from .base import EngineError, GenerationParams, StreamEvent


class TransformersStream:
    def __init__(self, engine: TransformersEngine, params: GenerationParams) -> None:
        self._cancel = threading.Event()
        self._queue: asyncio.Queue[StreamEvent | Exception | None] = asyncio.Queue()
        self._loop = asyncio.get_running_loop()
        # One worker thread: later requests wait here until earlier ones finish.
        self._future = self._loop.run_in_executor(engine.executor, self._run, engine, params)

    def _emit(self, item: StreamEvent | Exception | None) -> None:
        self._loop.call_soon_threadsafe(self._queue.put_nowait, item)

    def _run(self, engine: TransformersEngine, params: GenerationParams) -> None:
        try:
            for event in engine.generate(params, self._cancel):
                self._emit(event)
        except Exception as exc:  # surfaced to the consumer, never swallowed
            self._emit(EngineError(f"generation failed: {type(exc).__name__}: {exc}"))
        finally:
            self._emit(None)

    async def __aiter__(self) -> AsyncIterator[StreamEvent]:
        while True:
            item = await self._queue.get()
            if item is None:
                return
            if isinstance(item, Exception):
                raise item
            yield item

    async def aclose(self) -> None:
        self._cancel.set()
        await asyncio.shield(self._future)


def quantize_linear_int8(torch: Any, model: Any) -> None:
    """Replace every Linear with int8 weights and per-batch activation scaling, in place.

    PyTorch supplies the kernels (oneDNN or fbgemm). `torch.ao.quantization` is deprecated in
    favour of torchao; it is used here because it ships with the pinned torch release.
    """
    supported = torch.backends.quantized.supported_engines
    engine = next((e for e in ("onednn", "fbgemm", "x86", "qnnpack") if e in supported), None)
    if engine is None:
        raise RuntimeError(f"no int8 backend in this torch build: {supported}")
    torch.backends.quantized.engine = engine
    torch.ao.quantization.quantize_dynamic(
        model, {torch.nn.Linear}, dtype=torch.qint8, inplace=True
    )


class TransformersEngine:
    def __init__(
        self,
        model_path: str,
        device: str,
        dtype: str,
        threads: int = 0,
        quantization: str = "none",
    ) -> None:
        import torch
        from transformers import AutoModelForCausalLM

        if threads:
            torch.set_num_threads(threads)
        if device.startswith("cuda") and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but not available; refusing to fall back to CPU")
        self.torch = torch
        self.device = device
        self.tokenizer = load_tokenizer(model_path)
        self.model = (
            AutoModelForCausalLM.from_pretrained(
                model_path,
                dtype=getattr(torch, dtype),
                local_files_only=True,
                trust_remote_code=False,
            )
            .to(device)
            .eval()
        )
        if quantization == "int8-dynamic":
            quantize_linear_int8(torch, self.model)
        eos = self.model.generation_config.eos_token_id
        self.eos_ids = set(eos if isinstance(eos, list) else [eos])
        actual = str(next(self.model.parameters()).dtype)
        self.name = f"transformers {device} {actual}"
        if quantization != "none":
            self.name += f" + {quantization} linear"
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="generate")

    async def ready(self) -> bool:
        return True

    def count_tokens(self, messages: list[dict[str, str]]) -> int:
        return len(prompt_ids(self.tokenizer, messages))

    async def open(self, params: GenerationParams) -> TransformersStream:
        return TransformersStream(self, params)

    def generate(self, params: GenerationParams, cancel: threading.Event) -> Any:
        """Manual prefill-then-decode loop with a KV cache; yields decoded text increments."""
        torch = self.torch
        if cancel.is_set():
            return
        ids = prompt_ids(self.tokenizer, params.messages)
        if params.seed is not None:
            torch.manual_seed(params.seed)
        generated: list[int] = []
        emitted = ""
        reason = "length"
        with torch.inference_mode():
            step_input = torch.tensor([ids], device=self.device)
            past = None
            for _ in range(params.max_tokens):
                if cancel.is_set():
                    return
                out = self.model(
                    input_ids=step_input, past_key_values=past, use_cache=True, logits_to_keep=1
                )
                past = out.past_key_values
                logits = out.logits[0, -1]
                if params.temperature > 0:
                    probs = torch.softmax(logits.float() / params.temperature, dim=-1)
                    ordered, index = torch.sort(probs, descending=True)
                    keep = (torch.cumsum(ordered, 0) - ordered) < params.top_p
                    choice = torch.multinomial(ordered * keep, 1)
                    token = int(index[choice])
                else:
                    token = int(torch.argmax(logits))
                if token in self.eos_ids and not params.ignore_eos:
                    generated.append(token)
                    reason = "stop"
                    break
                generated.append(token)
                text = self.tokenizer.decode(generated, skip_special_tokens=True)
                # Hold back an incomplete multi-byte character until its remaining tokens arrive.
                if not text.endswith("\ufffd") and len(text) > len(emitted):
                    delta, emitted = text[len(emitted) :], text
                    yield StreamEvent(text=delta, completion_tokens=len(generated))
                step_input = torch.tensor([[token]], device=self.device)
        final = self.tokenizer.decode(generated, skip_special_tokens=True)
        yield StreamEvent(
            text=final[len(emitted) :],
            finish_reason=reason,
            prompt_tokens=len(ids),
            completion_tokens=len(generated),
        )

    async def close(self) -> None:
        self.executor.shutdown(wait=True, cancel_futures=True)
