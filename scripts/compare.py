"""Old against corrected results, generated from raw records.

    python scripts/compare.py

Writes docs/CORRECTED_RESULTS.md and refreshes the `summary` and `results` blocks in
README.md. Runs that are missing or marked PARTIAL or SUPERSEDED are listed as pending.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import fmean

sys.path.insert(0, str(Path(__file__).parent))
from recompute import audit

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
# (label, run name suffix). Legacy runs are pinned; corrected runs are the newest complete one.
GPU = {
    "old, seeds 1-3": "20261225T061623Z-gpu-core",
    "old confirm, seeds 2-4 (overlaps)": "20261225T135242Z-gpu-confirm",
    "new": ["gpu-high-v3", "gpu-low-v3"],
    "new confirm (disjoint)": ["gpu-confirm-v3"],
}
CPU = {
    "old, seeds 1-3": "20261225T080639Z-cpu-admission",
    "old confirm, seeds 2-4 (overlaps)": "20261225T141859Z-cpu-confirm",
    "new": ["cpu-core-v3"],
    "new confirm (disjoint)": ["cpu-confirm-v3"],
}


def usable(run: Path) -> bool:
    if (run / "PARTIAL.md").exists() or (run / "SUPERSEDED.md").exists():
        return False
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    events = json.loads((run / "events.json").read_text(encoding="utf-8"))
    return "finished_utc" in manifest and not any(e["event"] == "group_failed" for e in events)


def find(source: str | list[str]) -> tuple[list[Path], list[str]]:
    if isinstance(source, str):
        return [RESULTS / source], []
    found, pending = [], []
    for name in source:
        runs = [r for r in sorted(RESULTS.glob(f"*Z-{name}")) if usable(r)]
        if runs:
            found.append(runs[-1])
        else:
            pending.append(name)
    return found, pending


def tables(
    groups: dict, targets: tuple[str, str], cells: list[str], completion_limit: bool = True
) -> tuple[list[str], set[str]]:
    base, change = targets
    pending: set[str] = set()
    data: dict[str, dict] = {}
    for label, source in groups.items():
        runs, missing = find(source)
        pending.update(missing)
        data[label] = {}
        for run in runs:
            for key, value in audit(run).items():
                data[label][key] = {**value, "run": run.name}
    lines = []
    for cell in cells:
        lines += [
            f"### {cell.removeprefix('open-')} requests/s offered",
            "",
            f"| run | {base} compliant / offered | {change} compliant / offered | "
            f"{base} req/s | {change} req/s [min-max] | {change} per repetition | "
            f"{change} timeouts | gates |",
            "|---|--:|--:|--:|--:|---|--:|---|",
        ]
        for label in groups:
            a, b = data[label].get(f"{cell}|{base}"), data[label].get(f"{cell}|{change}")
            if not (a and b):
                lines.append(f"| {label} | not run | not run | | | | | |")
                continue
            version = "v2" if label.startswith("new") else "v1"

            def rates(entry: dict, v: str = version) -> list[float]:
                return [r["compliant_per_s"][v] for r in entry["repetitions"]]

            reps = ", ".join(f"{r['compliant'][version]}/{r['offered']}" for r in b["repetitions"])
            bad = sum(
                r["failed"] + r["timeout"] + r["cancelled"] + r["dropped"] + r["rejected"]
                for r in b["repetitions"]
            )
            gates = []
            if completion_limit and bad / b["offered"] > 0.01:
                gates.append(f"FAIL: {bad / b['offered']:.0%} not completed (limit 1%)")
            if min(rates(b)) <= max(rates(a)):
                gates.append("FAIL: ranges overlap")
            lines.append(
                f"| {label} | {a['compliant'][version]} / {a['offered']} | "
                f"{b['compliant'][version]} / {b['offered']} | {fmean(rates(a)):.3f} | "
                f"{fmean(rates(b)):.3f} [{min(rates(b)):.2f}-{max(rates(b)):.2f}] | {reps} | "
                f"{b['timeout']} | {'; '.join(gates) or 'pass'} |"
            )
        lines.append("")
    return lines, pending


def summary() -> list[str]:
    """Plain-language table for the top of the README, from the corrected runs only."""
    lines = [
        "| requests sent per second | without the limit | with the limit | repeat on new traffic |",
        "|---|--:|--:|--:|",
    ]
    rows = [("GPU", GPU, ("R1", "R3"), rate) for rate in ("0.25", "0.5", "1.0", "2.0")]
    rows.append(("CPU", CPU, ("Q64", "Q1"), "0.30"))
    for device, groups, targets, rate in rows:
        found: dict[str, list[tuple[float, float]]] = {}
        for label in ("new", "new confirm (disjoint)"):
            cells: dict[str, dict] = {}
            for run in find(groups[label])[0]:
                cells.update(audit(run))
            pair = [cells.get(f"open-{rate}|{t}") for t in targets]
            if all(pair):
                found[label] = [
                    (
                        fmean(r["compliant_per_s"]["v2"] for r in entry["repetitions"]),
                        sum(
                            r[k]
                            for r in entry["repetitions"]
                            for k in ("failed", "timeout", "cancelled", "dropped", "rejected")
                        )
                        / entry["offered"],
                    )
                    for entry in pair
                ]
        (before, _), (after, unfinished) = found["new"]
        repeat = found.get("new confirm (disjoint)")
        note = ""
        if device == "GPU" and unfinished > 0.01:
            note = f" (**fails**: {unfinished:.0%} unfinished)"
        again = f"{repeat[0][0]:.3f} \u2192 {repeat[1][0]:.3f}" if repeat else "not run"
        lines.append(f"| {device}, {rate} | {before:.3f} | {after:.3f}{note} | {again} |")
    return lines


def replace_block(text: str, name: str, body: list[str]) -> str:
    opening, closing = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    start, end = text.index(opening), text.index(closing) + len(closing)
    return text[:start] + "\n".join([opening, "", *body, "", closing]) + text[end:]


def main() -> None:
    gpu, gpu_pending = tables(GPU, ("R1", "R3"), ["open-1.0", "open-2.0", "open-0.5", "open-0.25"])
    cpu, cpu_pending = tables(CPU, ("Q64", "Q1"), ["open-0.30"], completion_limit=False)
    pending = sorted(gpu_pending | cpu_pending)
    note = [
        "Gates: rejected, failed or timed-out share at most 1% (the CPU plan has no such limit;",
        "Q1 rejects by design), and the change's per-repetition range must lie above the",
        "baseline's. `not completed` includes rejections. Rates are means over repetitions.",
        "",
    ]
    status = f"Not yet run: {', '.join(pending)}." if pending else "All planned runs are complete."
    doc = [
        "# Corrected results",
        "",
        "Generated by `python scripts/compare.py` from raw records. Do not edit.",
        "",
        "The old confirmation runs reused two of three arrival schedules from the runs they were",
        "meant to confirm ([audit](../results/audit-2026-12-25/schedule_audit_historical.json)).",
        "",
        status,
        "",
        *note,
        "## GPU: stock vLLM (R1) vs one request at a time (R3)",
        "",
        *gpu,
        "## CPU: queue of 64 (Q64) vs queue of 1 (Q1)",
        "",
        *cpu,
    ]
    (ROOT / "docs" / "CORRECTED_RESULTS.md").write_text("\n".join(doc), "utf-8", newline="\n")

    head, _ = tables(GPU, ("R1", "R3"), ["open-1.0", "open-2.0"])
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = replace_block(text, "results", [*head, status])
    text = replace_block(text, "summary", summary())
    readme.write_text(text, "utf-8", newline="\n")
    print(status)


if __name__ == "__main__":
    main()
