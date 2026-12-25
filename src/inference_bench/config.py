"""Typed configuration. Pinned model identity lives here so every path agrees on it."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml

MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
MODEL_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
MODEL_LICENSE = "apache-2.0"


@dataclass(frozen=True)
class GatewayConfig:
    engine: str = "fixture"  # fixture | transformers | vllm
    host: str = "127.0.0.1"
    port: int = 8080
    model_name: str = MODEL_ID
    model_path: str = ""  # local directory holding the pinned snapshot
    device: str = "cpu"
    dtype: str = "float32"
    quantization: str = "none"  # none | int8-dynamic (CPU reference loop only)
    upstream_url: str = "http://127.0.0.1:8000"
    policy: str = "count"  # count | token
    max_active: int = 4
    token_budget: int = 4096
    max_queue: int = 64
    aging_seconds: float = 2.0
    deadline_seconds: float = 60.0
    max_input_tokens: int = 1024
    max_output_tokens: int = 256
    context_limit: int = 2048
    max_body_bytes: int = 65536
    fixture_token_delay: float = 0.005
    fixture_first_delay: float = 0.01
    cpu_threads: int = 0

    def __post_init__(self) -> None:
        if self.policy not in ("count", "token"):
            raise ValueError(f"unknown admission policy: {self.policy}")
        if self.engine not in ("fixture", "transformers", "vllm"):
            raise ValueError(f"unknown engine: {self.engine}")
        if self.quantization not in ("none", "int8-dynamic"):
            raise ValueError(f"unknown quantization: {self.quantization}")
        if self.quantization != "none" and (self.engine, self.device) != ("transformers", "cpu"):
            raise ValueError("int8-dynamic applies only to the transformers engine on the CPU")
        if min(self.max_active, self.token_budget) < 1 or self.max_queue < 0:
            raise ValueError("admission limits must be positive (max_queue may be 0)")
        if self.deadline_seconds <= 0:
            raise ValueError("deadline_seconds must be positive")


@dataclass(frozen=True)
class SLO:
    """Per-request latency targets; a request is 'good' only if it meets all of them."""

    ttft_seconds: float
    tpot_seconds: float
    e2e_seconds: float


@dataclass(frozen=True)
class Plan:
    """A predeclared benchmark plan (see plans/)."""

    name: str
    version: int
    slo: SLO
    raw: dict[str, Any] = field(default_factory=dict)


def _read_mapping(path: str | Path | None) -> dict[str, Any]:
    if not path:
        return {}
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def load_slo(path: str | Path | None) -> SLO | None:
    """The optional `slo` block of a serving config; without it goodput is not counted."""
    data = _read_mapping(path).get("slo")
    return SLO(**data) if data else None


def load_gateway_config(path: str | Path | None = None, **overrides: Any) -> GatewayConfig:
    data = _read_mapping(path)
    data.pop("slo", None)
    data.update({k: v for k, v in overrides.items() if v is not None})
    known = {f.name for f in fields(GatewayConfig)}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown config keys: {sorted(unknown)}")
    return GatewayConfig(**data)


def load_plan(path: str | Path) -> Plan:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return Plan(name=data["name"], version=int(data["version"]), slo=SLO(**data["slo"]), raw=data)
