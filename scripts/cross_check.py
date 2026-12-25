"""Cross-check our timing against `vllm bench serve` on one identically configured server.

Order is ours, vLLM's, ours, so drift shows up as a gap between the two runs of ours.
Writes results/<stamp>-cross-check/.
"""

from __future__ import annotations

import asyncio
import json
import statistics
from datetime import UTC, datetime
from pathlib import Path

import httpx

from inference_bench.bench import servers
from inference_bench.bench.records import RequestRecord
from inference_bench.client import stream_chat
from inference_bench.config import MODEL_ID

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "vllm/vllm-openai:v0.35.0"
MODEL = str(ROOT / "models" / "qwen2.5-0.5b-instruct")
URL = "http://127.0.0.1:8000"
FLAGS = [
    "--dtype", "float16", "--max-model-len", "2048",
    "--gpu-memory-utilization", "0.75", "--max-num-seqs", "64",
]  # fmt: skip


async def ours() -> dict[str, float]:
    lines = (ROOT / "workloads" / "seed1" / "short.jsonl").read_text(encoding="utf-8")
    items = [json.loads(x) for x in lines.splitlines()[:24]]
    records = []
    async with httpx.AsyncClient(base_url=URL, trust_env=False, timeout=60) as client:
        for item in items:
            payload = {
                "model": MODEL_ID,
                "messages": item["messages"],
                "max_tokens": 64,
                "temperature": 0.0,
                "ignore_eos": True,
                "stream": True,
                "stream_options": {"include_usage": True},
            }
            records.append(
                await stream_chat(client, payload, RequestRecord(item["id"]), timeout=60)
            )
    ttft, tpot = [], []
    for r in records:
        assert r.status == "completed", r.error
        assert r.submitted is not None and r.first_content is not None
        assert r.last_content is not None and r.completion_tokens
        ttft.append(1000 * (r.first_content - r.submitted))
        tpot.append(1000 * (r.last_content - r.first_content) / (r.completion_tokens - 1))
    return {
        "requests": len(records),
        "median_ttft_ms": round(statistics.median(ttft), 1),
        "median_tpot_ms": round(statistics.median(tpot), 2),
        "mean_tpot_ms": round(statistics.mean(tpot), 2),
    }


def theirs(out: Path) -> dict[str, float]:
    text = servers.docker(
        "exec", servers.CONTAINER, "vllm", "bench", "serve",
        "--backend", "openai-chat", "--endpoint", "/v1/chat/completions",
        "--base-url", URL.replace("127.0.0.1", "localhost"), "--model", MODEL_ID,
        "--tokenizer", servers.CONTAINER_MODEL, "--dataset-name", "random",
        "--random-input-len", "128", "--random-output-len", "64", "--temperature", "0",
        "--ignore-eos", "--num-prompts", "24", "--max-concurrency", "1", "--seed", "1",
    )  # fmt: skip
    (out / "vllm_bench_serve.txt").write_text(text, encoding="utf-8")
    wanted = {
        "Median TTFT (ms):": "median_ttft_ms",
        "Median TPOT (ms):": "median_tpot_ms",
        "Mean TPOT (ms):": "mean_tpot_ms",
    }
    return {
        key: float(line.split()[-1])
        for line in text.splitlines()
        for label, key in wanted.items()
        if line.startswith(label)
    }


def main() -> None:
    out = ROOT / "results" / f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-cross-check"
    out.mkdir(parents=True)
    engine = servers.ContainerServer(
        IMAGE, MODEL, 8000, out / "vllm.txt", [],
        ["--model", servers.CONTAINER_MODEL, "--served-model-name", MODEL_ID, *FLAGS],
        "/health",
    )  # fmt: skip
    try:
        report = {"server_flags": FLAGS}
        report["ours_before"] = asyncio.run(ours())
        report["vllm_bench_serve"] = theirs(out)
        report["ours_after"] = asyncio.run(ours())
    finally:
        engine.stop()
    (out / "cross_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(out)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
