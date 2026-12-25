"""The R0 loop on a tiny random-weight Qwen2 built locally: checks mechanics, not quality."""

import asyncio

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from inference_bench.engines.base import GenerationParams  # noqa: E402

MESSAGES = [{"role": "user", "content": "abc abc"}]


class CharTokenizer:
    def apply_chat_template(self, messages, **_):
        return "".join(m["content"] for m in messages)

    def __call__(self, text, **_):
        return {"input_ids": [ord(c) % 60 for c in text]}

    def decode(self, ids, **_):
        return "".join(chr(97 + i % 26) for i in ids)


@pytest.fixture
def engine(monkeypatch):
    from inference_bench.engines import transformers_engine as module

    torch.manual_seed(0)
    config = transformers.Qwen2Config(
        vocab_size=64,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
        eos_token_id=63,
    )
    model = transformers.Qwen2ForCausalLM(config)
    model.generation_config.eos_token_id = 63
    monkeypatch.setattr(module, "load_tokenizer", lambda _: CharTokenizer())
    monkeypatch.setattr(transformers.AutoModelForCausalLM, "from_pretrained", lambda *a, **k: model)
    return module.TransformersEngine("unused", "cpu", "float32")


async def run(engine, **kw):
    stream = await engine.open(GenerationParams(MESSAGES, **kw))
    try:
        return [e async for e in stream]
    finally:
        await stream.aclose()


async def test_greedy_output_matches_transformers_generate(engine) -> None:
    events = await run(engine, max_tokens=12, ignore_eos=True)
    ids = torch.tensor([CharTokenizer()("abc abc")["input_ids"]])
    reference = engine.model.generate(
        ids, max_new_tokens=12, min_new_tokens=12, do_sample=False, pad_token_id=0
    )[0, ids.shape[1] :].tolist()
    assert "".join(e.text for e in events) == CharTokenizer().decode(reference)
    final = events[-1]
    assert (final.finish_reason, final.prompt_tokens, final.completion_tokens) == ("length", 7, 12)


async def test_aclose_stops_the_worker_thread(engine) -> None:
    steps = 0
    original = engine.model.forward

    def counting(*args, **kwargs):
        nonlocal steps
        steps += 1
        import time

        time.sleep(0.02)
        return original(*args, **kwargs)

    engine.model.forward = counting
    stream = await engine.open(GenerationParams(MESSAGES, max_tokens=100, ignore_eos=True))
    async for _ in stream:
        break
    await stream.aclose()
    stopped_at = steps
    await asyncio.sleep(0.1)
    assert steps == stopped_at < 100


async def test_generation_errors_reach_the_consumer(engine) -> None:
    from inference_bench.engines.base import EngineError

    def broken(*_, **__):
        raise RuntimeError("boom")

    engine.model.forward = broken
    with pytest.raises(EngineError, match="boom"):
        await run(engine, max_tokens=2)


async def test_int8_replaces_linear_layers_and_still_generates(engine) -> None:
    from inference_bench.engines.transformers_engine import quantize_linear_int8

    quantize_linear_int8(torch, engine.model)
    assert not any(type(m) is torch.nn.Linear for m in engine.model.modules())
    events = await run(engine, max_tokens=6, ignore_eos=True)
    assert events[-1].completion_tokens == 6
