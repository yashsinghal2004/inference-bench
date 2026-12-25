"""Batched decode at concurrency 1, 2 and 4, changing one variable: the weight dtype.

Same prompts, same engine flags, FP16 then FP32. For each cell: client TPOT, GPU clocks, power
and utilisation, and the engine's running-request count. Then a short kernel trace at
concurrency 1 and 2. Writes results/<stamp>-batching-diagnosis/; raw traces stay in runs/.
"""

from __future__ import annotations

import asyncio
import gzip
import json
import statistics
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from inference_bench.bench import servers
from inference_bench.bench.loadgen import closed_loop
from inference_bench.bench.redact import redact_tree
from inference_bench.bench.sampler import Sampler
from inference_bench.bench.stats import tpot, ttft
from inference_bench.bench.workload import load_workload
from inference_bench.config import MODEL_ID

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "vllm/vllm-openai:v0.35.0"
MODEL = str(ROOT / "models" / "qwen2.5-0.5b-instruct")
URL = "http://127.0.0.1:8000"
WIDTHS = (1, 2, 4)
REQUESTS = 8


def flags(dtype: str) -> list[str]:
    return [
        "--dtype", dtype, "--max-model-len", "2048",
        "--gpu-memory-utilization", "0.75", "--max-num-seqs", "64",
    ]  # fmt: skip


def kernels(traces: Path, items: list[dict[str, Any]], width: int) -> list[dict[str, Any]]:
    before = set(traces.rglob("*.json*"))
    httpx.post(f"{URL}/start_profile", trust_env=False, timeout=60).raise_for_status()
    asyncio.run(closed_loop(URL, [{**i, "max_tokens": 16} for i in items[:width]], width, MODEL_ID))
    httpx.post(f"{URL}/stop_profile", trust_env=False, timeout=300).raise_for_status()
    spent: Counter[str] = Counter()
    calls: Counter[str] = Counter()
    for path in set(traces.rglob("*.json*")) - before:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as handle:
            for event in json.load(handle).get("traceEvents", []):
                if event.get("cat") == "kernel":
                    spent[event["name"][:90]] += event.get("dur", 0)
                    calls[event["name"][:90]] += 1
    return [
        {"kernel": name, "total_ms": round(us / 1000, 1), "calls": calls[name]}
        for name, us in spent.most_common(6)
    ]


def measure(out: Path, dtype: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    traces = ROOT / "runs" / f"traces-{out.name}-{dtype}"
    traces.mkdir(parents=True)
    profiler = json.dumps({"profiler": "torch", "torch_profiler_dir": "/traces"})
    engine = servers.ContainerServer(
        IMAGE, MODEL, 8000, out / f"vllm_{dtype}.txt", ["-v", f"{traces}:/traces"],
        ["--model", servers.CONTAINER_MODEL, "--served-model-name", MODEL_ID, *flags(dtype),
         "--profiler-config", profiler],
        "/health",
    )  # fmt: skip
    report: dict[str, Any] = {"flags": flags(dtype), "cells": {}, "kernels": {}}
    label = ""
    try:
        asyncio.run(closed_loop(URL, items[-3:], 1, MODEL_ID))  # warm-up
        samples = out / f"samples_{dtype}.jsonl"
        with Sampler(samples, 0.5, True, f"{URL}/metrics", label=lambda: label):
            for width in WIDTHS:
                httpx.post(f"{URL}/reset_prefix_cache", trust_env=False, timeout=30)
                label = f"c{width}"
                records = asyncio.run(closed_loop(URL, items[:REQUESTS], width, MODEL_ID))
                label = ""
                done = [r for r in records if r.status == "completed"]
                report["cells"][f"c{width}"] = {
                    "completed": f"{len(done)}/{len(records)}",
                    "median_tpot_ms": round(
                        1000 * statistics.median(filter(None, map(tpot, done))), 1
                    ),
                    "median_ttft_ms": round(
                        1000 * statistics.median(filter(None, map(ttft, done))), 1
                    ),
                }
                print(dtype, f"c{width}", report["cells"][f"c{width}"], flush=True)
        rows = [json.loads(x) for x in samples.read_text(encoding="utf-8").splitlines()]
        for name, cell in report["cells"].items():
            mine = [r for r in rows if r["cell"] == name]
            for key in (
                "gpu_util_pct",
                "gpu_power_w",
                "gpu_sm_clock_mhz",
                "vram_used_mib",
                "vllm:num_requests_running",
                "host_ram_available_mib",
                "mains_power",
            ):
                values = [float(r[key]) for r in mine if key in r]
                if values:
                    cell[f"mean_{key}"] = round(statistics.fmean(values), 1)
        for width in (1, 2):
            report["kernels"][f"c{width}"] = kernels(traces, items, width)
    finally:
        engine.stop()
    return report


def main() -> None:
    out = ROOT / "results" / f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-batching-diagnosis"
    out.mkdir(parents=True)
    items = load_workload(ROOT / "workloads" / "seed1" / "short.jsonl")
    report: dict[str, Any] = {}
    for dtype in ("float16", "float32"):
        try:
            report[dtype] = measure(out, dtype, items)
        except Exception as exc:  # recorded: a configuration that does not fit is a result
            report[dtype] = {"error": str(exc)[-600:]}
        (out / "diagnosis.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    redact_tree(out)
    print(out)


if __name__ == "__main__":
    main()
