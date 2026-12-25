"""Report what each profile can do on this machine. Read-only: changes nothing."""

from __future__ import annotations

import importlib.metadata
import shutil
from pathlib import Path
from typing import Any

import psutil

from .bench.provenance import command
from .config import MODEL_REVISION

IMAGE = "vllm/vllm-openai:v0.35.0"


def check(model_path: Path) -> dict[str, Any]:
    ram = psutil.virtual_memory()
    packages: dict[str, str | None] = {}
    for name in ("torch", "transformers", "fastapi", "uvicorn", "httpx"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {
        "ram_total_gib": round(ram.total / 2**30, 1),
        "ram_available_gib": round(ram.available / 2**30, 1),
        "disk_free_gib": round(shutil.disk_usage(Path.cwd()).free / 2**30, 1),
        "gpu": command(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free,driver_version,compute_cap",
                "--format=csv,noheader",
            ]
        ),
        "docker_server": command(["docker", "version", "--format", "{{.Server.Version}}"]),
        "vllm_image": command(["docker", "image", "inspect", "-f", "{{.Id}}", IMAGE]),
        "packages": packages,
        "model_present": (model_path / "model.safetensors").exists(),
        "model_revision": MODEL_REVISION,
    }
