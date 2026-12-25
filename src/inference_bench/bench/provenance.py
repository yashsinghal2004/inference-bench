"""What exactly produced a run: code, packages, hardware and artifact hashes."""

from __future__ import annotations

import hashlib
import importlib.metadata
import platform
import subprocess
from pathlib import Path
from typing import Any

import psutil

SOURCE_DIRS = ("src", "configs", "plans", "workloads", "requirements")
PACKAGES = (
    "torch",
    "transformers",
    "tokenizers",
    "fastapi",
    "starlette",
    "uvicorn",
    "httpx",
    "pydantic",
    "prometheus-client",
    "numpy",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def command(args: list[str]) -> str | None:
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=30, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip()


def source_hash(root: Path) -> str:
    """Content hash of the source tree; line endings are normalised across platforms."""
    digest = hashlib.sha256()
    files = [root / "pyproject.toml"]
    for name in SOURCE_DIRS:
        files += (root / name).rglob("*")
    for path in sorted(files):
        if path.is_file() and "__pycache__" not in path.parts and ".egg-info" not in str(path):
            digest.update(path.relative_to(root).as_posix().encode())
            digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def collect(root: Path, model_path: str) -> dict[str, Any]:
    versions: dict[str, str | None] = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    status = command(["git", "-C", str(root), "status", "--porcelain"])
    model_files = {}
    if model_path:
        model_files = {
            p.name: sha256_file(p) for p in sorted(Path(model_path).iterdir()) if p.is_file()
        }
    return {
        "git_revision": command(["git", "-C", str(root), "rev-parse", "HEAD"]),
        "git_dirty": None if status is None else bool(status),
        "source_sha256": source_hash(root),
        "host": {
            "os": platform.platform(),
            "machine": platform.machine(),
            "cpu": platform.processor(),
            "logical_cpus": psutil.cpu_count(),
            "ram_total_mib": psutil.virtual_memory().total / 2**20,
            "python": platform.python_version(),
            "gpu": command(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.total,driver_version",
                    "--format=csv,noheader",
                ]
            ),
        },
        "host_packages": versions,
        "model_files_sha256": model_files,
    }
