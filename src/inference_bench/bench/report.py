"""Rebuild every table and chart from saved per-request records."""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from ..config import SLO
from .records import RequestRecord, read_records
from .schedule import fingerprint, issued, pairing_problems
from .stats import METRIC_VERSION, percentile, summarize

# Fixed colour per entity (validated default categorical palette, light surface).
COLOURS = {"R0": "#257de0", "R1": "#f47230", "R2": "#00b894", "R3": "#f2a600"}
EXTRA = ["#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]


def load_run(
    run: Path,
) -> tuple[
    dict[str, Any], dict[tuple[str, str], list[list[RequestRecord]]], dict[str, dict[str, Any]]
]:
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    cells = json.loads((run / "cells.json").read_text(encoding="utf-8"))
    grouped: dict[tuple[str, str], list[list[RequestRecord]]] = defaultdict(list)
    specs: dict[str, dict[str, Any]] = {}
    for entry in cells:
        grouped[(entry["cell"], entry["target"])].append(read_records(run / entry["file"]))
        specs[entry["cell"]] = entry["spec"]
    return manifest, grouped, specs


def aggregate(
    reps: list[list[RequestRecord]], slo: SLO, version: int = METRIC_VERSION
) -> dict[str, Any]:
    """Rates: mean and range across repetitions. Latency percentiles: pooled requests."""
    each = [summarize(r, slo, version) for r in reps]
    pooled = summarize([record for rep in reps for record in rep], slo, version)

    def across(key: str) -> tuple[float, float, float]:
        values = [s[key] for s in each]
        return statistics.fmean(values), min(values), max(values)

    return {
        "reps": len(reps),
        "offered": pooled["offered"],
        "completed": pooled["completed"],
        "rejected": pooled["rejected"],
        "timeout": pooled["timeout"],
        "failed": pooled["failed"] + pooled["cancelled"] + pooled["dropped"],
        "good_share": pooled["good_share"],
        "goodput_rps": across("goodput_rps"),
        "completed_rps": across("completed_rps"),
        "output_tokens_per_s": across("output_tokens_per_s"),
        **{
            k: pooled[k]
            for k in (
                "ttft",
                "tpot",
                "e2e",
                "queue_wait",
                "inter_chunk",
                "schedule_lag",
                "prompt_tokens_mean",
                "completion_tokens_mean",
                "stopped_early",
            )
        },
    }


def _ms(value: float | None) -> str:
    return "–" if value is None else f"{value * 1000:.0f}"


def _range(value: tuple[float, float, float], digits: int = 2) -> str:
    mean, low, high = value
    return f"{mean:.{digits}f} [{low:.{digits}f}–{high:.{digits}f}]"


def resources(run: Path) -> list[str]:
    lines = []
    for path in sorted((run / "servers").glob("*.samples.jsonl")):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        busy = [r for r in rows if r.get("cell")]
        if not busy:
            continue

        def peak(key: str, source: list[dict[str, Any]]) -> str:
            values = [r[key] for r in source if key in r]
            return f"{max(values):.0f}" if values else "–"

        util = [r["gpu_util_pct"] for r in busy if "gpu_util_pct" in r]
        kv = [r["vllm:kv_cache_usage_perc"] for r in busy if "vllm:kv_cache_usage_perc" in r]
        rss_keys = sorted({k for r in rows for k in r if k.endswith("_rss_mib")})
        low_ram = min(r["host_ram_available_mib"] for r in busy)
        cpu = statistics.fmean(r["host_cpu_pct"] for r in busy)
        lines.append(
            f"| {path.name.removesuffix('.samples.jsonl')} | {len(busy)} | "
            f"{f'{statistics.fmean(util):.0f}' if util else '–'} | {peak('vram_used_mib', busy)} | "
            f"{f'{max(kv) * 100:.1f}' if kv else '–'} | "
            f"{peak('vllm:num_requests_running', busy)} | "
            f"{peak('vllm:num_requests_waiting', busy)} | {cpu:.0f} | {low_ram:.0f} | "
            f"{', '.join(f'{k[:-8]} {peak(k, rows)}' for k in rss_keys) or '–'} |"
        )
    if not lines:
        return []
    return [
        "## Resources (1 s sampling, during measured cells)",
        "",
        "GPU and VRAM are whole-device (desktop included). `–` means not sampled.",
        "",
        "| server | samples | mean GPU % | peak VRAM MiB | peak KV cache % | peak running |"
        " peak waiting | mean host CPU % | min host RAM free MiB | peak RSS MiB |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|---|",
        *lines,
        "",
    ]


def compute_device(manifest: dict[str, Any]) -> str:
    """What executed the model. The host having a GPU does not mean the run used it."""
    kinds = {s["type"] for s in manifest["suite"]["servers"].values()}
    if kinds & {"vllm", "transformers-gpu"}:
        return str(manifest["host"].get("gpu") or "GPU (unrecorded)")
    if "transformers-cpu" in kinds:
        return f"CPU only ({manifest['host'].get('cpu', 'unrecorded')})"
    return "none (fixture backend, no model)"


def run_banner(manifest: dict[str, Any]) -> str:
    """Say plainly what a run is worth before any number is shown."""
    if manifest["kind"] == "simulated":
        return "SIMULATED RUN — not evidence of model or GPU performance."
    notes = []
    if manifest["kind"] != "genuine":
        notes.append("PILOT RUN — real model, exploratory only, not comparison evidence.")
    if "finished_utc" not in manifest:
        notes.append("PARTIAL RUN — interrupted before every planned cell completed.")
    return " ".join(notes)


def charts(
    out: Path, rows: dict[str, list[tuple[float, str, dict[str, Any]]]], label: str, simulated: bool
) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    made = []
    for filename, title, ylabel, series in (
        (
            "goodput_vs_load.png",
            "Goodput vs offered load",
            "goodput (good requests/s)",
            [("goodput", "-")],
        ),
        (
            "ttft_vs_load.png",
            "Time to first token vs offered load",
            "TTFT (ms)",
            [("p50", "-"), ("p95", "--")],
        ),
    ):
        fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
        extra = iter(EXTRA)
        for target, points in sorted(rows.items()):
            colour = COLOURS.get(target) or next(extra)
            points = sorted(points, key=lambda p: p[0])
            x = [p[0] for p in points]
            for key, style in series:
                if key == "goodput":
                    values = [p[2]["goodput_rps"] for p in points]
                    ax.errorbar(
                        x,
                        [v[0] for v in values],
                        yerr=[[v[0] - v[1] for v in values], [v[2] - v[0] for v in values]],
                        color=colour,
                        linewidth=2,
                        marker="o",
                        markersize=7,
                        capsize=3,
                        label=target,
                    )
                else:
                    y = [(p[2]["ttft"][key] or float("nan")) * 1000 for p in points]
                    ax.plot(
                        x,
                        y,
                        style,
                        color=colour,
                        linewidth=2,
                        marker="o",
                        markersize=6,
                        label=f"{target} {key.upper()}",
                    )
        ax.set_title(("SIMULATED — " if simulated else "") + title, loc="left", color="#191919")
        ax.set_xlabel("offered load (requests/s)", color="#666666")
        ax.set_ylabel(ylabel, color="#666666")
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors="#666666")
        ax.legend(frameon=False)
        counts = sorted({p[2]["offered"] for points in rows.values() for p in points})
        fig.text(
            0.01,
            0.01,
            f"{label} · n per point: {counts[0]}–{counts[-1]} requests",
            fontsize=7,
            color="#666666",
        )
        if simulated:
            fig.text(
                0.5,
                0.5,
                "SIMULATED DATA",
                fontsize=40,
                color="#ec4647",
                alpha=0.25,
                ha="center",
                va="center",
                rotation=25,
            )
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        fig.savefig(out / filename)
        plt.close(fig)
        made.append(filename)
    return made


def check_records(run: Path) -> list[str]:
    """Pairing and integrity problems. Versioned runs must have none; see `build_report`."""
    cells = json.loads((run / "cells.json").read_text(encoding="utf-8"))
    grouped: dict[tuple[str, int], dict[str, list[RequestRecord]]] = defaultdict(dict)
    planned: dict[tuple[str, int], set[str]] = defaultdict(set)
    problems = []
    for entry in cells:
        slot = f"{entry['target']}/{entry['cell']}/rep{entry['rep']}"
        path = run / entry["file"]
        if not path.is_file():
            raise ValueError(f"missing records file for {slot}")
        try:
            records = read_records(path)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError(f"corrupt records file for {slot}: {exc}") from exc
        key = (entry["cell"], entry["rep"])
        grouped[key][entry["target"]] = records
        planned[key].add(entry["spec"]["mode"])
        if "offered" in entry:
            if len(records) != entry["offered"]:
                problems.append(f"{slot}: {len(records)} records, {entry['offered']} offered")
            elif entry["spec"]["mode"] == "open":
                offsets = [row[2] for row in issued(records)]
                if fingerprint(offsets) != entry["schedule_sha256"]:
                    problems.append(f"{slot}: arrival offsets differ from the planned schedule")
            if fingerprint([row[1] for row in issued(records)]) != entry["workload_sha256"]:
                problems.append(f"{slot}: prompts differ from the planned workload")
    for (cell, rep), targets in sorted(grouped.items()):
        found = pairing_problems(dict(targets), planned[(cell, rep)] == {"open"})
        problems += [f"{cell}/rep{rep}: {p}" for p in found]
    return problems


def per_repetition(run: Path, slo: SLO, version: int) -> list[str]:
    lines = [
        "## Per repetition",
        "",
        "Compliant = completed within every latency target. A repetition is one sample; the",
        "requests inside it are not independent repetitions.",
        "",
        "| cell | target | rep | compliant/offered | compliant req/s | completed | timeout |",
        "|---|---|--:|--:|--:|--:|--:|",
    ]
    cells = json.loads((run / "cells.json").read_text(encoding="utf-8"))
    for entry in sorted(cells, key=lambda e: (e["cell"], e["target"], e["rep"])):
        s = summarize(read_records(run / entry["file"]), slo, version)
        lines.append(
            f"| {entry['cell']} | {entry['target']} | {entry['rep']} | {s['good']} / "
            f"{s['offered']} | {s['goodput_rps']:.3f} | {s['completed']} | {s['timeout']} |"
        )
    return [*lines, ""]


def build_report(run: Path, out_dir: Path | None = None) -> Path:
    """Render into the run directory, or into `out_dir` to leave saved evidence untouched."""
    manifest, grouped, specs = load_run(run)
    slo = SLO(**manifest["plan"]["slo"])
    simulated = manifest["kind"] == "simulated"
    version = manifest.get("metric_version", 1)
    legacy = manifest.get("seed_scheme", "legacy") == "legacy"
    problems = check_records(run)
    complete = "finished_utc" in manifest and not any(
        e["event"] == "group_failed"
        for e in json.loads((run / "events.json").read_text(encoding="utf-8"))
    )
    if problems and not legacy and complete:
        raise ValueError(f"unmatched or altered records: {'; '.join(problems[:5])}")
    target_dir = out_dir or run
    target_dir.mkdir(parents=True, exist_ok=True)
    aggregates = {key: aggregate(reps, slo, version) for key, reps in grouped.items()}
    out = [f"# Benchmark report: {manifest['run']}", ""]
    if banner := run_banner(manifest):
        out += [f"> **{banner}**", ""]
    if legacy and any(s["mode"] == "open" for s in specs.values()):
        out += [
            "> **Legacy arrival seeds** (suite seed + repetition): schedules can be identical in",
            f"> another run, so do not count such runs as independent. Metric version {version}.",
            "",
        ]
    if problems:
        out += ["> **Unmatched records**, do not pair these: " + "; ".join(problems[:8]), ""]
    hw = manifest["host"]
    out += [
        f"- Model: `{manifest['model']['id']}` @ `{manifest['model']['revision'][:12]}`",
        f"- Compute device: {compute_device(manifest)}; host: {hw['os']}",
        f"- Image: `{manifest.get('image', {}).get('tag', 'none (host Python)')}`",
        f"- Source hash `{manifest['source_sha256'][:16]}`, git "
        f"`{manifest.get('git_revision') or 'not a repository'}`",
        f"- SLO (plan `{manifest['plan']['name']}` v{manifest['plan']['version']}): TTFT ≤ "
        f"{slo.ttft_seconds}s, TPOT ≤ {slo.tpot_seconds * 1000:.0f}ms, end-to-end ≤ "
        f"{slo.e2e_seconds}s",
        "",
        "Rates are mean [min–max] across repetitions; latencies pool all completed requests.",
        "`–` marks a percentile the sample cannot support (P95 needs 20, P99 needs 100).",
        "",
    ]
    load_rows: dict[str, list[tuple[float, str, dict[str, Any]]]] = defaultdict(list)
    for cell in dict.fromkeys(c for c, _ in aggregates):
        spec = specs[cell]
        shape = (
            f"closed loop, concurrency {spec['concurrency']}"
            if spec["mode"] == "closed"
            else f"open loop, {spec['rate']} req/s for {spec['duration']}s"
        )
        out += [
            f"## {cell} — {spec['workload']}, {shape}",
            "",
            "| target | reps | offered | ok | rejected | timeout | failed | good % | "
            "goodput/s | ok req/s | out tok/s | TTFT p50/p95/p99 ms | TPOT p50/p95 ms | "
            "E2E p50/p95 ms | queue p50/p95 ms |",
            "|---|" + "--:|" * 14,
        ]
        for (name, target), a in sorted(aggregates.items()):
            if name != cell:
                continue
            out.append(
                f"| {target} | {a['reps']} | {a['offered']} | {a['completed']} | "
                f"{a['rejected']} | {a['timeout']} | {a['failed']} | {a['good_share'] * 100:.0f} | "
                f"{_range(a['goodput_rps'])} | {_range(a['completed_rps'])} | "
                f"{_range(a['output_tokens_per_s'], 0)} | "
                f"{'/'.join(_ms(a['ttft'][f'p{q}']) for q in (50, 95, 99))} | "
                f"{_ms(a['tpot']['p50'])}/{_ms(a['tpot']['p95'])} | "
                f"{_ms(a['e2e']['p50'])}/{_ms(a['e2e']['p95'])} | "
                f"{_ms(a['queue_wait']['p50'])}/{_ms(a['queue_wait']['p95'])} |"
            )
            if spec["mode"] == "open":
                load_rows[target].append((spec["rate"], cell, a))
        out.append("")
        details = [
            f"{t}: prompt {a['prompt_tokens_mean'] or 0:.0f} / output "
            f"{a['completion_tokens_mean'] or 0:.0f} tokens (mean), "
            f"{a['stopped_early']} stopped early, inter-chunk p50 "
            f"{_ms(a['inter_chunk']['p50'])} ms, scheduling lag p95 "
            f"{_ms(a['schedule_lag']['p95'])} ms"
            for (name, t), a in sorted(aggregates.items())
            if name == cell
        ]
        out += [f"- {d}" for d in details] + [""]
    if load_rows:
        device = compute_device(manifest)
        if not device.startswith("CPU"):
            device = device.split(", ")[0]  # GPU name without memory and driver
        label = f"{manifest['model']['id']} · {device}"
        for filename in charts(target_dir, load_rows, label, simulated):
            out += [f"![{filename}]({filename})", ""]
    out += per_repetition(run, slo, version)
    quality_files = sorted((run / "quality").glob("*.json"))
    if quality_files:
        out += [
            "## Output quality (greedy, normal stopping)",
            "",
            "| target | rep | exact | JSON parsed |",
            "|---|--:|--:|--:|",
        ]
        for path in quality_files:
            q = json.loads(path.read_text(encoding="utf-8"))
            s = q["score"]
            out.append(
                f"| {q['target']} | {q['rep']} | {s['exact']}/{s['tasks']} | "
                f"{s['json_valid']}/{s['json_tasks']} |"
            )
        out.append("")
    out += resources(run)
    events = json.loads((run / "events.json").read_text(encoding="utf-8"))
    out += [
        "## Server starts",
        "",
        "| server | cold start s | VRAM before → after load MiB |",
        "|---|--:|--:|",
    ]
    out += [
        f"| {e['server']} | {e['cold_start_s']} | {e['vram_before_mib']} → "
        f"{e['vram_after_load_mib']} |"
        for e in events
        if e["event"] == "server_ready"
    ]
    failures = [e for e in events if e["event"] == "group_failed"]
    if failures:
        out += ["", "## Failed server groups (kept, not discarded)", ""]
        out += [f"- {e['group']} rep {e['rep']}: {e['error'][:400]}" for e in failures]
    path = target_dir / "report.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    (target_dir / "summary.json").write_text(
        json.dumps({f"{c}|{t}": a for (c, t), a in aggregates.items()}, indent=2), encoding="utf-8"
    )
    return path


__all__ = ["aggregate", "build_report", "load_run", "percentile"]
