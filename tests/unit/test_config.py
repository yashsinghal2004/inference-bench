from pathlib import Path

import pytest

from inference_bench.config import GatewayConfig, load_gateway_config, load_plan, load_slo

ROOT = Path(__file__).parents[2]


@pytest.mark.parametrize(
    ("config", "plan"),
    [
        ("gateway", "plan-v2"),
        ("gateway-compose", "plan-v2"),
        ("gateway-cpu", "plan-cpu-v1"),
    ],
)
def test_serving_configs_count_goodput_against_the_declared_slo(config: str, plan: str) -> None:
    path = ROOT / "configs" / f"{config}.yaml"
    load_gateway_config(path)
    assert load_slo(path) == load_plan(ROOT / "plans" / f"{plan}.yaml").slo


def test_slo_block_is_optional(tmp_path: Path) -> None:
    path = tmp_path / "gateway.yaml"
    path.write_text("engine: fixture\n", encoding="utf-8")
    assert load_slo(path) is None
    assert load_slo(None) is None


@pytest.mark.parametrize(
    "settings",
    [
        {"engine": "vllm", "quantization": "int8-dynamic"},
        {"engine": "transformers", "device": "cuda", "quantization": "int8-dynamic"},
        {"engine": "transformers", "quantization": "int4"},
    ],
)
def test_unsupported_quantization_is_refused_not_ignored(settings: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        GatewayConfig(**settings)
