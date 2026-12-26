"""Background resource sampling. Units are recorded in the field names."""

from __future__ import annotations

import json
import re
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import psutil

ENGINE_METRICS = re.compile(
    r"^(vllm:(?:num_requests_running|num_requests_waiting|kv_cache_usage_perc|"
    r"prefix_cache_queries_total|prefix_cache_hits_total|num_preemptions_total|"
    r"generation_tokens_total|prompt_tokens_total))(?:\{[^}]*\})?\s+([0-9.eE+-]+)$",
    re.M,
)


def gpu_sample() -> dict[str, float]:
    """Whole-device numbers from nvidia-smi (includes the desktop's own VRAM use)."""
    try:
        out = (
            subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=utilization.gpu,memory.used,power.draw,temperature.gpu,memory.total,"
                    "clocks.sm,clocks.mem",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            .stdout.strip()
            .splitlines()[0]
        )
    except (OSError, subprocess.SubprocessError, IndexError):
        return {}
    names = (
        "gpu_util_pct",
        "vram_used_mib",
        "gpu_power_w",
        "gpu_temp_c",
        "vram_total_mib",
        "gpu_sm_clock_mhz",
        "gpu_mem_clock_mhz",
    )
    values: dict[str, float] = {}
    for name, raw in zip(names, out.split(","), strict=False):
        try:
            values[name] = float(raw)
        except ValueError:
            continue
    return values


def engine_sample(metrics_url: str) -> dict[str, float]:
    try:
        text = httpx.get(metrics_url, timeout=2.0, trust_env=False).text
    except httpx.HTTPError:
        return {}
    out: dict[str, float] = {}
    for name, value in ENGINE_METRICS.findall(text):
        out[name] = out.get(name, 0.0) + float(value)
    return out


class Sampler:
    def __init__(
        self,
        path: Path,
        interval: float = 1.0,
        gpu: bool = True,
        engine_url: str | None = None,
        pids: dict[str, int] | None = None,
        label: Callable[[], str] = lambda: "",
    ) -> None:
        self.path, self.interval, self.gpu = path, interval, gpu
        self.engine_url, self.pids, self.label = engine_url, pids or {}, label
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _sample(self) -> dict[str, Any]:
        row: dict[str, Any] = {
            "t": time.time(),
            "cell": self.label(),
            "host_ram_available_mib": psutil.virtual_memory().available / 2**20,
            "host_cpu_pct": psutil.cpu_percent(interval=None),
        }
        if battery := psutil.sensors_battery():
            row["mains_power"] = bool(battery.power_plugged)
        for name, pid in self.pids.items():
            try:
                process = psutil.Process(pid)
                family = [process, *process.children(recursive=True)]
                row[f"{name}_rss_mib"] = sum(p.memory_info().rss for p in family) / 2**20
            except psutil.Error:
                continue
        if self.gpu:
            row.update(gpu_sample())
        if self.engine_url:
            row.update(engine_sample(self.engine_url))
        return row

    def _run(self) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            while not self._stop.is_set():
                handle.write(json.dumps(self._sample()) + "\n")
                handle.flush()
                self._stop.wait(self.interval)

    def __enter__(self) -> Sampler:
        psutil.cpu_percent(interval=None)
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join(timeout=10)
