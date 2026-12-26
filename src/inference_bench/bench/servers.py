"""Start, warm and stop the servers a suite compares. Everything binds to 127.0.0.1."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from ..config import MODEL_ID

CONTAINER = "inference-bench-server"
CONTAINER_MODEL = "/model"


def wait_ready(url: str, timeout: float, alive: Any) -> float:
    """Seconds until `url` answers 200. Fails fast if the process or container has exited."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            if httpx.get(url, timeout=2.0, trust_env=False).status_code == 200:
                return time.monotonic() - start
        except httpx.HTTPError:
            pass
        if not alive():
            raise RuntimeError(f"server exited before becoming ready: {url}")
        time.sleep(1.0)
    raise TimeoutError(f"server not ready after {timeout:.0f}s: {url}")


class Server:
    url: str
    cold_start_seconds: float = 0.0
    pid: int | None = None
    command: list[str]

    def stop(self) -> None:
        raise NotImplementedError


class GatewayProcess(Server):
    """The gateway (or the R0 reference loop behind it) as a host subprocess."""

    def __init__(
        self,
        settings: dict[str, Any],
        port: int,
        log_path: Path,
        slo: dict[str, float] | None,
        root: Path,
    ) -> None:
        config = {**settings, "port": port, "host": "127.0.0.1"}
        config_path = log_path.with_suffix(".config.json")
        config_path.write_text(
            json.dumps({"gateway": config, "slo": slo}, indent=2), encoding="utf-8"
        )
        self.url = f"http://127.0.0.1:{port}"
        self.command = [
            sys.executable,
            "-m",
            "inference_bench.cli",
            "serve",
            "--run-config",
            str(config_path),
        ]
        self._log = log_path.open("w", encoding="utf-8")
        self.process = subprocess.Popen(
            self.command, stdout=self._log, stderr=subprocess.STDOUT, cwd=root
        )
        self.pid = self.process.pid
        try:
            self.cold_start_seconds = wait_ready(
                f"{self.url}/health/ready", 300, lambda: self.process.poll() is None
            )
        except BaseException:
            self.stop()
            raise

    def stop(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self._log.close()


def docker(*args: str, check: bool = True) -> str:
    done = subprocess.run(
        ["docker", *args], capture_output=True, encoding="utf-8", errors="replace", check=False
    )
    if check and done.returncode:
        raise RuntimeError(f"docker {args[0]} failed: {done.stderr.strip()[-800:]}")
    return done.stdout.strip()


def vm_available_mib(image: str) -> float:
    """Memory available to a new container, read inside the Docker VM.

    On Windows the WSL2 VM keeps host memory after a container exits, so host free memory
    understates what the next container can use.
    """
    text = docker("run", "--rm", "--entrypoint", "cat", image, "/proc/meminfo")
    line = next(x for x in text.splitlines() if x.startswith("MemAvailable:"))
    return int(line.split()[1]) / 1024


class ContainerServer(Server):
    def __init__(
        self,
        image: str,
        model_path: str,
        port: int,
        log_path: Path,
        run_args: list[str],
        command: list[str],
        health: str,
    ) -> None:
        self.url = f"http://127.0.0.1:{port}"
        self.log_path = log_path
        docker("rm", "-f", CONTAINER, check=False)
        args = [
            "run",
            "-d",
            "--name",
            CONTAINER,
            "--gpus",
            "all",
            "--shm-size",
            "1g",
            "-p",
            f"127.0.0.1:{port}:8000",
            "-v",
            f"{Path(model_path).resolve()}:{CONTAINER_MODEL}:ro",
            "-e",
            "HF_HUB_OFFLINE=1",
            "-e",
            "TRANSFORMERS_OFFLINE=1",
            "-e",
            "VLLM_NO_USAGE_STATS=1",
            *run_args,
            image,
            *command,
        ]
        self.command = ["docker", *args]
        start = time.monotonic()
        docker(*args)
        try:
            wait_ready(f"{self.url}{health}", 900, self._alive)
        except BaseException:
            self.stop()
            raise
        self.cold_start_seconds = time.monotonic() - start

    def _alive(self) -> bool:
        return docker("inspect", "-f", "{{.State.Running}}", CONTAINER, check=False) == "true"

    def stop(self) -> None:
        done = subprocess.run(["docker", "logs", CONTAINER], capture_output=True, check=False)
        self.log_path.write_bytes(done.stdout + done.stderr)
        docker("rm", "-f", CONTAINER, check=False)


def vllm_server(
    image: str, model_path: str, port: int, log_path: Path, flags: list[str]
) -> ContainerServer:
    command = ["--model", CONTAINER_MODEL, "--served-model-name", MODEL_ID, *flags]
    # Dev mode only exposes /reset_prefix_cache; the port is bound to 127.0.0.1.
    run_args = ["-e", "VLLM_SERVER_DEV_MODE=1"]
    return ContainerServer(image, model_path, port, log_path, run_args, command, "/health")


def transformers_gpu_server(
    image: str, model_path: str, port: int, log_path: Path, settings: dict[str, Any], root: Path
) -> ContainerServer:
    """R0 inside the vLLM image: same GPU, torch and transformers as the engine under test."""
    config = {
        **settings,
        "engine": "transformers",
        "device": "cuda",
        "host": "0.0.0.0",
        "port": 8000,
        "model_path": CONTAINER_MODEL,
        "model_name": MODEL_ID,
    }
    config_path = log_path.with_suffix(".config.json")
    config_path.write_text(json.dumps({"gateway": config, "slo": None}, indent=2), encoding="utf-8")
    run_args = [
        "-v",
        f"{(root / 'src').resolve()}:/app/src:ro",
        "-v",
        f"{config_path.resolve()}:/app/run.json:ro",
        "-e",
        "PYTHONPATH=/app/src",
        "--entrypoint",
        "python3",
    ]
    command = ["-m", "inference_bench.cli", "serve", "--run-config", "/app/run.json"]
    return ContainerServer(image, model_path, port, log_path, run_args, command, "/health/ready")
