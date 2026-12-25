"""Execute a suite file: server groups x targets x load cells x repetitions."""

from __future__ import annotations

import asyncio
import json
import random
import sys
import time
import traceback
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import psutil
import yaml

from ..config import MODEL_ID, MODEL_LICENSE, MODEL_REVISION, load_plan
from . import provenance, quality, servers
from .loadgen import closed_loop, open_loop
from .records import write_records
from .redact import redact_tree
from .sampler import Sampler, gpu_sample
from .schedule import CellPlan, config_fingerprint, order_rng, plan_cell, scheme_of
from .stats import summarize
from .workload import load_workload

GATEWAY_BASE_PORT = 8100
ENGINE_PORT = 8000


def load_suite(path: Path) -> dict[str, Any]:
    suite: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    scheme_of(suite)
    for name, target in suite["targets"].items():
        if target["server"] not in suite["servers"]:
            raise ValueError(f"target {name} references unknown server {target['server']}")
    return suite


def require_memory(
    spec: dict[str, Any],
    name: str,
    gpu: dict[str, float],
    ram_available_mib: float,
    vm_available_mib: float | None = None,
) -> None:
    """Refuse to start a server on a machine already under memory pressure."""
    vram = spec.get("min_free_vram_mib")
    if vram and "vram_used_mib" in gpu and "vram_total_mib" in gpu:
        free = gpu["vram_total_mib"] - gpu["vram_used_mib"]
        if free < vram:
            raise RuntimeError(f"only {free:.0f} MiB VRAM free; {name} needs {vram}")
    ram = spec.get("min_free_ram_mib")
    if ram and ram_available_mib < ram:
        raise RuntimeError(f"only {ram_available_mib:.0f} MiB RAM free; {name} needs {ram}")
    vm = spec.get("min_free_vm_mib")
    if vm and vm_available_mib is not None and vm_available_mib < vm:
        raise RuntimeError(
            f"only {vm_available_mib:.0f} MiB free in the Docker VM; {name} needs {vm}"
        )


def require_mains(suite: dict[str, Any]) -> None:
    """Battery power changes clock speeds, so a suite can refuse to measure on it."""
    if not suite.get("require_mains"):
        return
    battery = psutil.sensors_battery()
    if battery is not None and not battery.power_plugged:
        raise RuntimeError("running on battery; this suite requires mains power")


class Run:
    def __init__(
        self, root: Path, suite_path: Path, model_path: str, results: Path | None = None
    ) -> None:
        self.root = root
        self.suite = load_suite(suite_path)
        self.plan = load_plan(root / self.suite["plan"])
        self.model_path = model_path
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        self.dir = (results or root / "results") / f"{stamp}-{self.suite['name']}"
        for sub in ("cells", "servers", "quality"):
            (self.dir / sub).mkdir(parents=True, exist_ok=False)
        self.cells: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.label = ""
        self.manifest: dict[str, Any] = {
            "run": self.dir.name,
            "kind": self.suite["kind"],  # genuine | simulated | smoke
            "started_utc": stamp,
            "suite": self.suite,
            "plan": self.plan.raw,
            "metric_version": int(self.plan.raw.get("metric_version", 1)),
            "seed_scheme": scheme_of(self.suite),
            "argv": sys.argv,
            "model": {"id": MODEL_ID, "revision": MODEL_REVISION, "license": MODEL_LICENSE},
            **provenance.collect(root, model_path),
        }
        overrides = {s["image"] for s in self.suite["servers"].values() if "image" in s}
        self.manifest["image_overrides"] = {
            tag: servers.docker("image", "inspect", "-f", "{{.Id}}", tag) for tag in overrides
        }
        if image := self.suite.get("image"):
            self.manifest["image"] = {
                "tag": image,
                "id": servers.docker("image", "inspect", "-f", "{{.Id}}", image),
                "packages": servers.docker(
                    "run", "--rm", "--entrypoint", "pip", image, "freeze"
                ).splitlines(),
            }
        self.save()

    def save(self) -> None:
        for name, value in (
            ("manifest.json", self.manifest),
            ("cells.json", self.cells),
            ("events.json", self.events),
        ):
            (self.dir / name).write_text(json.dumps(value, indent=2), encoding="utf-8")

    def event(self, what: str, **data: Any) -> None:
        self.events.append({"t": time.time(), "event": what, **data})
        print(f"[{datetime.now():%H:%M:%S}] {what} {data if data else ''}", flush=True)
        self.save()

    def start_server(self, name: str, tag: str) -> servers.Server:
        spec = self.suite["servers"][name]
        log_path = self.dir / "servers" / f"{tag}.txt"
        baseline = gpu_sample().get("vram_used_mib")
        kind = spec["type"]
        image = spec.get("image", self.suite.get("image"))
        require_mains(self.suite)
        require_memory(
            spec,
            name,
            gpu_sample(),
            psutil.virtual_memory().available / 2**20,
            servers.vm_available_mib(image) if spec.get("min_free_vm_mib") else None,
        )
        if kind == "vllm":
            server: servers.Server = servers.vllm_server(
                image, self.model_path, ENGINE_PORT, log_path, spec.get("flags", [])
            )
        elif kind == "transformers-gpu":
            server = servers.transformers_gpu_server(
                image,
                self.model_path,
                ENGINE_PORT,
                log_path,
                spec.get("gateway", {}),
                self.root,
            )
        elif kind in ("transformers-cpu", "fixture"):
            settings = {
                **spec.get("gateway", {}),
                "model_name": MODEL_ID,
                "engine": "fixture" if kind == "fixture" else "transformers",
                "model_path": self.model_path,
            }
            server = servers.GatewayProcess(settings, ENGINE_PORT, log_path, None, self.root)
        else:
            raise ValueError(f"unknown server type: {kind}")
        loaded = gpu_sample().get("vram_used_mib")
        self.event(
            "server_ready",
            server=tag,
            cold_start_s=round(server.cold_start_seconds, 1),
            vram_before_mib=baseline,
            vram_after_load_mib=loaded,
            command=server.command,
        )
        return server

    def start_gateways(self, group: str, tag: str) -> dict[str, servers.Server]:
        out: dict[str, servers.Server] = {}
        port = GATEWAY_BASE_PORT
        try:
            for name, target in self.suite["targets"].items():
                if target["server"] != group or target.get("via") != "gateway":
                    continue
                settings = {
                    **target.get("gateway", {}),
                    "engine": "vllm",
                    "model_name": MODEL_ID,
                    "model_path": self.model_path,
                    "upstream_url": f"http://127.0.0.1:{ENGINE_PORT}",
                }
                if self.suite["servers"][group]["type"] == "fixture":
                    raise ValueError("a gateway target requires a vllm server")
                out[name] = servers.GatewayProcess(
                    settings,
                    port,
                    self.dir / "servers" / f"{tag}__{name}.txt",
                    self.plan.raw["slo"],
                    self.root,
                )
                port += 1
        except BaseException:
            for gateway in out.values():
                gateway.stop()
            raise
        return out

    def items(self, workload: str) -> list[dict[str, Any]]:
        return load_workload(self.root / self.suite["workload_dir"] / f"{workload}.jsonl")

    async def cell(self, url: str, cell: dict[str, Any], plan: CellPlan) -> list[Any]:
        ignore_eos = self.suite.get("ignore_eos", True)
        timeout = self.plan.raw["client_timeout_seconds"]
        if cell["mode"] == "closed":
            return await closed_loop(
                url, plan.items, cell["concurrency"], MODEL_ID, ignore_eos, timeout
            )
        return await open_loop(url, plan.items, plan.offsets, MODEL_ID, ignore_eos, timeout)

    def warmup(self, url: str) -> None:
        items = self.items(self.suite["warmup"]["workload"])
        count = self.suite["warmup"]["requests"]
        chosen = [items[-(i % len(items)) - 1] for i in range(count)]
        records = asyncio.run(closed_loop(url, chosen, 1, MODEL_ID))
        failed = [r.error for r in records if r.status != "completed"]
        if failed:
            raise RuntimeError(f"warm-up failed: {failed[:3]}")

    def run_quality(self, target: str, url: str, rep: int) -> None:
        tasks = quality.tasks()
        records = asyncio.run(
            closed_loop(url, tasks, 1, MODEL_ID, ignore_eos=False, keep_text=True)
        )
        by_id = {r.request_id.split("#")[0]: r for r in records}
        results = [
            {
                **quality.grade(t, by_id[t["id"]].text or ""),
                "answer": by_id[t["id"]].text,
                "status": by_id[t["id"]].status,
            }
            for t in tasks
        ]
        scores = quality.score(results)
        out = {"target": target, "rep": rep, "score": scores, "results": results}
        (self.dir / "quality" / f"{target}__rep{rep}.json").write_text(
            json.dumps(out, indent=2), encoding="utf-8"
        )
        self.event("quality", target=target, **scores)

    def execute(self) -> Path:
        rng = order_rng(self.suite)
        for rep in range(self.suite["reps"]):
            groups = list(self.suite["servers"])
            rng.shuffle(groups)
            for group in groups:
                self.run_group(group, rep, rng)
        self.manifest["finished_utc"] = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        self.save()
        redact_tree(self.dir)
        return self.dir

    def run_group(self, group: str, rep: int, rng: random.Random) -> None:
        tag = f"{group}__rep{rep}"
        targets = {n: t for n, t in self.suite["targets"].items() if t["server"] == group}
        server: servers.Server | None = None
        gateways: dict[str, servers.Server] = {}
        try:
            server = self.start_server(group, tag)
            gateways = self.start_gateways(group, tag)
            urls = {n: gateways[n].url if n in gateways else server.url for n in targets}
            engine = self.suite["servers"][group]["type"]
            pids = {f"gateway_{n}": g.pid for n, g in gateways.items() if g.pid}
            if server.pid:
                pids["server"] = server.pid
            sampler = Sampler(
                self.dir / "servers" / f"{tag}.samples.jsonl",
                gpu=engine in ("vllm", "transformers-gpu"),
                engine_url=f"{server.url}/metrics" if engine == "vllm" else None,
                pids=pids,
                label=lambda: self.label,
            )
            with sampler:
                for url in urls.values():
                    self.warmup(url)
                for cell in self.suite["cells"]:
                    order = [n for n in targets if n in cell.get("targets", targets)]
                    rng.shuffle(order)
                    for name in order:
                        self.run_cell(cell, name, urls[name], rep, engine, server, group)
                for name, url in urls.items():
                    if rep < self.suite.get("quality_reps", 1):
                        self.run_quality(name, url, rep)
                if engine == "vllm":
                    text = httpx.get(f"{server.url}/metrics", trust_env=False).text
                    (self.dir / "servers" / f"{tag}.metrics.txt").write_text(text, encoding="utf-8")
        except Exception as exc:  # a failed group is recorded, never silently discarded
            self.event(
                "group_failed",
                group=group,
                rep=rep,
                error=str(exc),
                trace=traceback.format_exc()[-1500:],
            )
        finally:
            for gateway in gateways.values():
                gateway.stop()
            if server:
                server.stop()

    def run_cell(
        self,
        cell: dict[str, Any],
        target: str,
        url: str,
        rep: int,
        engine: str,
        server: servers.Server,
        group: str,
    ) -> None:
        name = f"{target}__{cell['name']}__rep{rep}"
        if cell.get("reset_prefix_cache") and engine == "vllm":
            # Cold-cache start for every prefix cell, so runs cannot contaminate each other.
            reset = httpx.post(f"{server.url}/reset_prefix_cache", trust_env=False, timeout=30)
            self.event("reset_prefix_cache", cell=name, status=reset.status_code)
            if reset.status_code != 200:
                raise RuntimeError(f"prefix cache reset failed with {reset.status_code}")
        require_mains(self.suite)
        plan = plan_cell(self.suite, cell, rep, self.items(cell["workload"]))
        self.label = name
        records = asyncio.run(self.cell(url, cell, plan))
        self.label = ""
        write_records(self.dir / "cells" / f"{name}.jsonl", records)
        summary = summarize(records, self.plan.slo, self.manifest["metric_version"])
        self.cells.append(
            {
                "file": f"cells/{name}.jsonl",
                "target": target,
                "server": group,
                "cell": cell["name"],
                "rep": rep,
                "spec": cell,
                "offered": len(plan.items),
                "arrival_seed": plan.arrival_seed,
                "schedule_sha256": plan.schedule_sha256,
                "workload_sha256": plan.workload_sha256,
                "config_sha256": config_fingerprint(self.suite, target),
            }
        )
        self.event(
            "cell",
            name=name,
            completed=f"{summary['completed']}/{summary['offered']}",
            good=summary["good"],
            goodput=round(summary["goodput_rps"], 3),
            ttft_p50=summary["ttft"]["p50"],
        )
