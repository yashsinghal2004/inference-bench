from __future__ import annotations

from ..config import GatewayConfig
from .base import Engine


def build_engine(config: GatewayConfig) -> Engine:
    """Import backends lazily so the fixture profile needs no torch."""
    if config.engine == "fixture":
        from .fixture import FixtureEngine

        return FixtureEngine(config.fixture_first_delay, config.fixture_token_delay)
    if config.engine == "transformers":
        from .transformers_engine import TransformersEngine

        return TransformersEngine(
            config.model_path,
            config.device,
            config.dtype,
            threads=config.cpu_threads,
            quantization=config.quantization,
        )
    from .vllm_upstream import VLLMEngine

    return VLLMEngine(config.upstream_url, config.model_name, config.model_path)
