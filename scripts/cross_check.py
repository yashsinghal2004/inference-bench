"""Cross-check our client against `vllm bench serve` with identical inputs.

One server, prefix caching off (vLLM's tool sends a test request first, which would warm the
cache for its first prompt only). Both clients send the same message contents, in the same
order, one at a time, greedy, 64 forced output tokens, to /v1/chat/completions; the server
applies the chat template. Parity is asserted only if the server-reported input and output
token counts match request by request. Order: ours, theirs, ours, theirs.
Writes results/<stamp>-cross-check-matched/.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from inference_bench.bench import servers
from inference_bench.bench.records import RequestRecord
from inference_bench.bench.redact import redact_tree
from inference_bench.bench.stats import tpot, ttft
from inference_bench.bench.workload import load_workload
from inference_bench.client import stream_chat
from inference_bench.config import MODEL_ID

ROOT = Path(__file__).resolve().parents[1]
# The stock image lacks pandas, which the custom dataset needs. Build once:
#   printf 'FROM vllm/vllm-openai:v0.35.0\nRUN pip install --no-cache-dir pandas\n' |
#     docker build -t inference-bench/vllm-bench:0.35.0 -
IMAGE = "inference-bench/vllm-bench:0.35.0"
MODEL = str(ROOT / "models" / "qwen2.5-0.5b-instruct")
URL = "http://127.0.0.1:8000"
FLAGS = [
    "--dtype", "float16", "--max-model-len", "2048", "--gpu-memory-utilization", "0.75",
    "--max-num-seqs", "64", "--no-enable-prefix-caching",
]  # fmt: skip
COUNT, OUTPUT_TOKENS = 24, 64


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "input_tokens": [r["input"] for r in rows],
        "output_tokens": [r["output"] for r in rows],
        "median_ttft_ms": round(statistics.median(r["ttft_ms"] for r in rows), 1),
        "median_tpot_ms": round(statistics.median(r["tpot_ms"] for r in rows), 2),
        "mean_tpot_ms": round(statistics.fmean(r["tpot_ms"] for r in rows), 2),
        "requests": rows,
    }


async def ours(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    async with httpx.AsyncClient(base_url=URL, trust_env=False, timeout=60) as client:
        for item in items:
            payload = {
                "model": MODEL_ID,
                "messages": item["messages"],
                "max_tokens": OUTPUT_TOKENS,
                "temperature": 0.0,
                "ignore_eos": True,
                "stream": True,
                "stream_options": {"include_usage": True, "continuous_usage_stats": True},
            }
            r = await stream_chat(client, payload, RequestRecord(item["id"]), timeout=60)
            first, per_token = ttft(r), tpot(r)
            if r.status != "completed" or first is None or per_token is None:
                raise RuntimeError(f"{item['id']}: {r.status} {r.error}")
            rows.append(
                {
                    "input": r.prompt_tokens,
                    "output": r.completion_tokens,
                    "ttft_ms": 1000 * first,
                    "tpot_ms": 1000 * per_token,
                }
            )
    return rows


def theirs(out: Path, dataset: Path, tag: str) -> list[dict[str, Any]]:
    servers.docker("cp", str(dataset), f"{servers.CONTAINER}:/tmp/prompts.jsonl")
    text = servers.docker(
        "exec", servers.CONTAINER, "vllm", "bench", "serve",
        "--backend", "openai-chat", "--endpoint", "/v1/chat/completions",
        "--base-url", "http://localhost:8000", "--model", MODEL_ID,
        "--tokenizer", servers.CONTAINER_MODEL,
        "--dataset-name", "custom", "--dataset-path", "/tmp/prompts.jsonl",
        "--skip-chat-template", "--disable-shuffle", "--custom-output-len", str(OUTPUT_TOKENS),
        "--temperature", "0", "--ignore-eos", "--num-prompts", str(COUNT),
        "--max-concurrency", "1", "--save-result", "--save-detailed",
        "--result-dir", "/tmp", "--result-filename", "detail.json",
    )  # fmt: skip
    (out / f"vllm_bench_{tag}.txt").write_text(text, encoding="utf-8")
    servers.docker("cp", f"{servers.CONTAINER}:/tmp/detail.json", str(out / f"detail_{tag}.json"))
    detail = json.loads((out / f"detail_{tag}.json").read_text(encoding="utf-8"))
    if any(detail["errors"]):
        raise RuntimeError(f"vllm bench reported errors: {detail['errors'][:3]}")
    return [
        {
            "input": n_in,
            "output": n_out,
            "ttft_ms": 1000 * first,
            "tpot_ms": 1000 * sum(gaps) / (n_out - 1),
        }
        for n_in, n_out, first, gaps in zip(
            detail["input_lens"],
            detail["output_lens"],
            detail["ttfts"],
            detail["itls"],
            strict=True,
        )
    ]


def main() -> None:
    out = ROOT / "results" / f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-cross-check-matched"
    out.mkdir(parents=True)
    items = load_workload(ROOT / "workloads" / "seed1" / "short.jsonl")[:COUNT]
    dataset = out / "prompts.jsonl"
    dataset.write_text(
        "".join(
            json.dumps({"prompt": i["messages"][-1]["content"], "output_tokens": OUTPUT_TOKENS})
            + "\n"
            for i in items
        ),
        encoding="utf-8",
        newline="\n",
    )
    engine = servers.ContainerServer(
        IMAGE, MODEL, 8000, out / "vllm.txt", [],
        ["--model", servers.CONTAINER_MODEL, "--served-model-name", MODEL_ID, *FLAGS],
        "/health",
    )  # fmt: skip
    report: dict[str, Any] = {
        "server_flags": FLAGS,
        "prompts_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        "runs": {},
    }
    try:
        asyncio.run(ours(items[-3:]))  # warm-up
        for round_ in (1, 2):
            report["runs"][f"ours_{round_}"] = summary(asyncio.run(ours(items)))
            report["runs"][f"vllm_{round_}"] = summary(theirs(out, dataset, str(round_)))
    finally:
        engine.stop()
    runs = report["runs"].values()
    report["token_counts_match"] = all(
        len({json.dumps(run[key]) for run in runs}) == 1
        for key in ("input_tokens", "output_tokens")
    )
    (out / "cross_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    redact_tree(out)
    print(out)
    print("token counts match:", report["token_counts_match"])
    for name, run in report["runs"].items():
        print(name, run["median_ttft_ms"], "ms TTFT,", run["median_tpot_ms"], "ms TPOT")


if __name__ == "__main__":
    main()
