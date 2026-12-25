"""Live vLLM checks that need a GPU: failure drills, `vllm bench serve` cross-check, GPU trace.

Writes to results/<stamp>-live-checks/. Each section records its own failure and the rest still
run. Every container and process it starts is removed at the end.
"""

from __future__ import annotations

import gzip
import json
import sys
import threading
import time
import traceback
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from inference_bench.bench import servers
from inference_bench.config import MODEL_ID

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "vllm/vllm-openai:v0.35.0"
MODEL = str(ROOT / "models" / "qwen2.5-0.5b-instruct")
ENGINE, GATEWAY = "http://127.0.0.1:8000", "http://127.0.0.1:8100"


def body(max_tokens: int = 16) -> dict[str, Any]:
    return {
        "model": MODEL_ID,
        "messages": [{"role": "user", "content": "Count upwards from one."}],
        "max_tokens": max_tokens,
        "ignore_eos": True,
        "stream": True,
    }


def client() -> httpx.Client:
    return httpx.Client(base_url=GATEWAY, trust_env=False, timeout=60)


def ask(max_tokens: int = 16) -> tuple[int, bool]:
    """Return (status, stream reached [DONE])."""
    with client() as c:
        r = c.post("/v1/chat/completions", json=body(max_tokens))
        return r.status_code, "[DONE]" in r.text


def metric(url: str, name: str) -> float:
    text = httpx.get(f"{url}/metrics", trust_env=False, timeout=10).text
    return sum(float(x.split()[-1]) for x in text.splitlines() if x.startswith(name))


def drained() -> bool:
    for _ in range(50):
        if (
            metric(GATEWAY, "gateway_active_requests") == 0
            and metric(ENGINE, "vllm:num_requests_running") == 0
        ):
            return True
        time.sleep(0.2)
    return False


def open_stream(c: httpx.Client, max_tokens: int) -> Any:
    return c.stream("POST", "/v1/chat/completions", json=body(max_tokens))


def read_first_content(lines: Any) -> None:
    for line in lines:
        if '"content"' in line:
            return
    raise RuntimeError("stream ended before any content")


def saturation() -> dict[str, Any]:
    results: list[tuple[int, bool]] = []
    threads = [threading.Thread(target=lambda: results.append(ask(200))) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    statuses = sorted(s for s, _ in results)
    return {"statuses": statuses, "passed": 429 in statuses and 200 in statuses and drained()}


def disconnect() -> dict[str, Any]:
    with client() as c, open_stream(c, 256) as response:
        read_first_content(response.iter_lines())
    empty = drained()
    follow = ask()
    return {"drained": empty, "follow_up": follow, "passed": empty and follow == (200, True)}


def slow_backend() -> dict[str, Any]:
    servers.docker("pause", servers.CONTAINER)
    try:
        status, _ = ask()
    finally:
        servers.docker("unpause", servers.CONTAINER)
    follow = ask()
    return {
        "status": status,
        "follow_up": follow,
        "passed": status >= 500 and follow == (200, True),
    }


def killed_backend() -> dict[str, Any]:
    with client() as c, open_stream(c, 256) as response:
        lines = response.iter_lines()
        read_first_content(lines)
        servers.docker("kill", servers.CONTAINER)
        rest = "\n".join(lines)
    explicit = '"error"' in rest and "[DONE]" not in rest
    ready_down = httpx.get(f"{GATEWAY}/health/ready", trust_env=False, timeout=10).status_code
    status_down, _ = ask()
    servers.docker("start", servers.CONTAINER)
    servers.wait_ready(f"{ENGINE}/health", 900, lambda: True)
    follow = ask()
    return {
        "partial_stream_marked_error": explicit,
        "ready_while_down": ready_down,
        "status_while_down": status_down,
        "follow_up_after_restart": follow,
        "passed": explicit and ready_down == 503 and status_down >= 500 and follow == (200, True),
    }


def cross_check(out: Path) -> dict[str, Any]:
    """vLLM's own load generator on the same server: compare TTFT and TPOT with ours."""
    command = [
        "exec", servers.CONTAINER, "vllm", "bench", "serve",
        "--backend", "openai-chat", "--endpoint", "/v1/chat/completions",
        "--base-url", ENGINE, "--model", MODEL_ID, "--tokenizer", servers.CONTAINER_MODEL,
        "--dataset-name", "random", "--random-input-len", "128", "--random-output-len", "64",
        "--ignore-eos", "--num-prompts", "24", "--max-concurrency", "1", "--seed", "1",
    ]  # fmt: skip
    text = servers.docker(*command)
    (out / "vllm_bench_serve.txt").write_text(text, encoding="utf-8")
    keep = [x for x in text.splitlines() if "TTFT" in x or "TPOT" in x or "Successful" in x]
    return {"summary": keep, "passed": bool(keep)}


def gpu_trace(out: Path, traces: Path) -> dict[str, Any]:
    """Kernel time by name with one and with two concurrent requests."""
    summary: dict[str, Any] = {}
    for width in (1, 2):
        before = set(traces.rglob("*.json*"))
        httpx.post(f"{ENGINE}/start_profile", trust_env=False, timeout=60).raise_for_status()
        # The gateway admits one at a time, so concurrency is driven at the engine directly.
        threads = [
            threading.Thread(
                target=lambda: httpx.post(
                    f"{ENGINE}/v1/chat/completions", json=body(16), trust_env=False, timeout=60
                )
            )
            for _ in range(width)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        httpx.post(f"{ENGINE}/stop_profile", trust_env=False, timeout=300).raise_for_status()
        time.sleep(5)
        time_by_kernel: Counter[str] = Counter()
        calls: Counter[str] = Counter()
        for path in set(traces.rglob("*.json*")) - before:
            opener = gzip.open if path.suffix == ".gz" else open
            with opener(path, "rt", encoding="utf-8") as handle:
                for event in json.load(handle).get("traceEvents", []):
                    if event.get("cat") == "kernel":
                        time_by_kernel[event["name"][:90]] += event.get("dur", 0)
                        calls[event["name"][:90]] += 1
        summary[f"concurrency_{width}"] = [
            {"kernel": k, "total_ms": v / 1000, "calls": calls[k]}
            for k, v in time_by_kernel.most_common(10)
        ]
    (out / "gpu_kernels.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return {"passed": all(summary.values())}


def main() -> int:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "results" / f"{stamp}-live-checks"
    traces = ROOT / "runs" / f"traces-{stamp}"  # raw traces are large and stay local
    out.mkdir(parents=True)
    traces.mkdir(parents=True)
    report: dict[str, Any] = {}

    def section(name: str, action: Callable[[], dict[str, Any]]) -> None:
        print(f"... {name}", flush=True)
        try:
            report[name] = action()
        except Exception as exc:
            report[name] = {
                "passed": False,
                "error": str(exc),
                "trace": traceback.format_exc()[-800:],
            }
        print(f"    {'PASS' if report[name]['passed'] else 'FAIL'}", flush=True)
        (out / "checks.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    profiler = json.dumps({"profiler": "torch", "torch_profiler_dir": "/traces"})
    engine = gateway = None
    try:
        engine = servers.ContainerServer(
            IMAGE,
            MODEL,
            8000,
            out / "vllm.txt",
            ["-v", f"{traces}:/traces"],
            ["--model", servers.CONTAINER_MODEL, "--served-model-name", MODEL_ID,
             "--dtype", "float16", "--max-model-len", "2048",
             "--gpu-memory-utilization", "0.75", "--profiler-config", profiler],
            "/health",
        )  # fmt: skip
        gateway = servers.GatewayProcess(
            {"engine": "vllm", "model_path": MODEL, "upstream_url": ENGINE, "policy": "count",
             "max_active": 1, "max_queue": 1, "deadline_seconds": 30},
            8100,
            out / "gateway.txt",
            None,
            ROOT,
        )  # fmt: skip
        section("saturation", saturation)
        section("mid_stream_disconnect", disconnect)
        section("slow_backend", slow_backend)
        section("vllm_bench_serve", lambda: cross_check(out))
        section("gpu_trace", lambda: gpu_trace(out, traces))
        section("killed_backend_and_recovery", killed_backend)
    finally:
        if gateway:
            gateway.stop()
        if engine:
            engine.stop()
    print(out / "checks.json")
    return 0 if report and all(r["passed"] for r in report.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
