"""ib: doctor, download, workload, serve, chat, smoke, bench, report, schedule-audit,
failure-drill, down."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

from .config import MODEL_ID, MODEL_REVISION, SLO, GatewayConfig, load_gateway_config, load_slo

MODEL_FILES = [
    "config.json",
    "generation_config.json",
    "merges.txt",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "vocab.json",
    "LICENSE",
]
ROOT = Path.cwd()
DEFAULT_MODEL = ROOT / "models" / "qwen2.5-0.5b-instruct"


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .engines import build_engine
    from .gateway import create_app

    if args.run_config:
        data = json.loads(Path(args.run_config).read_text(encoding="utf-8"))
        config = GatewayConfig(**data["gateway"])
        slo = SLO(**data["slo"]) if data.get("slo") else None
    else:
        config = load_gateway_config(
            args.config, engine=args.engine, port=args.port, host=args.host
        )
        slo = load_slo(args.config)
    if config.engine != "fixture" and not config.model_path:
        config = load_gateway_config(None, **{**config.__dict__, "model_path": str(DEFAULT_MODEL)})
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    app = create_app(config, build_engine(config), slo)
    uvicorn.run(app, host=config.host, port=config.port, access_log=False, log_level="info")
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    import httpx

    from .bench.records import RequestRecord
    from .bench.stats import e2e, tpot, ttft
    from .client import stream_chat

    async def go() -> int:
        body = {
            "model": MODEL_ID,
            "messages": [{"role": "user", "content": args.prompt}],
            "max_tokens": args.max_tokens,
            "stream": True,
        }
        async with httpx.AsyncClient(base_url=args.url, trust_env=False, timeout=120) as client:
            backend = (await client.get("/health/ready")).json().get("backend")
            print(f"backend: {backend}")
            record = await stream_chat(
                client, body, RequestRecord("cli"), on_text=lambda t: print(t, end="", flush=True)
            )
        print()

        def ms(value: float | None) -> str:
            return "n/a" if value is None else f"{value * 1000:.0f} ms"

        print(
            f"status={record.status} finish={record.finish_reason} "
            f"tokens={record.prompt_tokens}+{record.completion_tokens} "
            f"ttft={ms(ttft(record))} tpot={ms(tpot(record))} total={ms(e2e(record))}"
            + (f" error={record.error}" if record.error else "")
        )
        return 0 if record.status == "completed" else 1

    return asyncio.run(go())


def cmd_smoke(args: argparse.Namespace) -> int:
    """Deterministic offline check: framing, one request, cancellation, no leaked capacity."""
    import httpx

    from .drills import body, disconnect_after_first_content, drained, send, serving
    from .engines.fixture import FixtureEngine

    async def go() -> int:
        engine = FixtureEngine(first_delay=0.01, token_delay=0.01)
        async with serving(GatewayConfig(), engine) as (url, state):
            async with httpx.AsyncClient(base_url=url, trust_env=False) as client:
                first = await send(client, body(MODEL_ID, 4))
                assert first.status == "completed" and first.finish_reason == "length", first
                assert first.completion_tokens == 4, first
                assert await disconnect_after_first_content(client, body(MODEL_ID, 200))
                assert await drained(state, 3.0) and engine.active == 0, "leaked capacity"
                again = await send(client, body(MODEL_ID, 2))
                assert again.status == "completed", again
        print("SMOKE PASSED (fixture backend: simulated tokens, real HTTP/SSE)")
        return 0

    return asyncio.run(go())


def cmd_download(args: argparse.Namespace) -> int:
    from huggingface_hub import hf_hub_download

    for name in MODEL_FILES:
        hf_hub_download(MODEL_ID, name, revision=MODEL_REVISION, local_dir=args.model_path)
        print("ok", name)
    return 0


def cmd_workload(args: argparse.Namespace) -> int:
    from .bench.workload import build_workloads

    out = ROOT / "workloads" / f"seed{args.seed}"
    print(json.dumps(build_workloads(args.model_path, out, args.seed), indent=2))
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    from .bench.report import build_report
    from .bench.runner import Run

    model = "" if args.no_model else str(Path(args.model_path).resolve())
    run = Run(ROOT, Path(args.suite), model)
    directory = run.execute()
    print("report:", build_report(directory))
    return 1 if any(e["event"] == "group_failed" for e in run.events) else 0


def cmd_report(args: argparse.Namespace) -> int:
    from .bench.report import build_report

    print(build_report(Path(args.run), Path(args.out) if args.out else None))
    return 0


def cmd_schedule_audit(args: argparse.Namespace) -> int:
    """Check arrival schedules of planned suites, or of saved runs. Loads no model."""
    from .bench.schedule import audit_runs, audit_suites

    paths = [Path(p) for p in args.paths]
    result = audit_runs(paths) if args.records else audit_suites(ROOT, paths)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for row in result["schedules"]:
        print(f"{row['slot']:60} n={row['requests']:4} {row['schedule_sha256'][:12]}")
    for message in result["warnings"]:
        print("warning:", message)
    for message in result["problems"]:
        print("PROBLEM:", message)
    print(f"{len(result['schedules'])} schedules, {len(result['problems'])} problems")
    return 1 if result["problems"] else 0


def cmd_drill(_: argparse.Namespace) -> int:
    from .drills import main as drill_main

    return drill_main()


def cmd_doctor(args: argparse.Namespace) -> int:
    from .doctor import check

    print(json.dumps(check(Path(args.model_path)), indent=2))
    return 0


def cmd_down(_: argparse.Namespace) -> int:
    """Remove only the container this project creates."""
    from .bench.servers import CONTAINER, docker

    docker("rm", "-f", CONTAINER, check=False)
    print(f"removed container {CONTAINER} (if it existed)")
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="ib", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, func: object) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=(getattr(func, "__doc__", None) or name))
        p.set_defaults(func=func)
        return p

    serve = add("serve", cmd_serve)
    serve.add_argument("--config")
    serve.add_argument("--engine", choices=["fixture", "transformers", "vllm"])
    serve.add_argument("--port", type=int)
    serve.add_argument("--host", help="bind address (default: config value, 127.0.0.1)")
    serve.add_argument("--run-config", help=argparse.SUPPRESS)
    chat = add("chat", cmd_chat)
    chat.add_argument("prompt")
    chat.add_argument("--url", default="http://127.0.0.1:8080")
    chat.add_argument("--max-tokens", type=int, default=64)
    add("smoke", cmd_smoke)
    for name, func in (("download", cmd_download), ("doctor", cmd_doctor)):
        add(name, func).add_argument("--model-path", default=str(DEFAULT_MODEL))
    workload = add("workload", cmd_workload)
    workload.add_argument("--seed", type=int, default=1)
    workload.add_argument("--model-path", default=str(DEFAULT_MODEL))
    bench = add("bench", cmd_bench)
    bench.add_argument("suite")
    bench.add_argument("--model-path", default=str(DEFAULT_MODEL))
    bench.add_argument("--no-model", action="store_true", help="fixture suites need no weights")
    report = add("report", cmd_report)
    report.add_argument("run")
    report.add_argument("--out", help="write here instead of into the run directory")
    audit = add("schedule-audit", cmd_schedule_audit)
    audit.add_argument("paths", nargs="+", help="suite files, or run directories with --records")
    audit.add_argument("--records", action="store_true", help="audit saved per-request records")
    audit.add_argument("--json", help="also write the result to this file")
    add("failure-drill", cmd_drill)
    add("down", cmd_down)
    args = parser.parse_args(argv)
    result: int = args.func(args)
    return result


if __name__ == "__main__":
    sys.exit(main())
