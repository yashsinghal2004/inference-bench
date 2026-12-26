"""Recompute cell results from raw JSONL without using the package's statistics or renderer.

    python scripts/recompute.py OUT_DIR RUN_DIR [RUN_DIR ...]

Writes measurement_audit.json and .md to OUT_DIR. Run folders are only read.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import fmean

OUTCOMES = ("completed", "rejected", "timeout", "failed", "cancelled", "dropped")


def compliant(r: dict, slo: dict, strict: bool, from_schedule: bool = False) -> bool:
    start = r["scheduled"] if from_schedule else r["submitted"]
    first, last, done, tokens = (
        r["first_content"],
        r["last_content"],
        r["done"],
        r["completion_tokens"],
    )
    if r["status"] != "completed" or start is None or first is None:
        return False
    if strict:
        if not tokens or (tokens > 1 and last is None):
            return False
        times = [t for t in (r["submitted"], first, last, done) if t is not None]
        if times != sorted(times):
            return False
    if first - start > slo["ttft_seconds"] or done - start > slo["e2e_seconds"]:
        return False
    if tokens and tokens > 1 and last is not None:
        return (last - first) / (tokens - 1) <= slo["tpot_seconds"]
    return True


def audit(run: Path) -> dict:
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    slo = manifest["plan"]["slo"]
    cells: dict[str, list[dict]] = {}
    for entry in json.loads((run / "cells.json").read_text(encoding="utf-8")):
        text = (run / entry["file"]).read_text(encoding="utf-8")
        records = [json.loads(line) for line in text.splitlines() if line.strip()]
        offered = len(records)
        outcomes = {s: sum(r["status"] == s for r in records) for s in OUTCOMES}
        assert sum(outcomes.values()) == offered, f"{entry['file']}: unaccounted outcomes"
        wall = max(r["done"] for r in records) - min(r["scheduled"] for r in records)
        good = {
            "v1": sum(compliant(r, slo, False) for r in records),
            "v2": sum(compliant(r, slo, True) for r in records),
            "v2_timed_from_schedule": sum(compliant(r, slo, True, True) for r in records),
        }
        cells.setdefault(f"{entry['cell']}|{entry['target']}", []).append(
            {
                "rep": entry["rep"],
                "offered": offered,
                **outcomes,
                "compliant": good,
                "wall_seconds": round(wall, 3),
                "compliant_per_s": {k: v / wall for k, v in good.items()},
            }
        )
    summary_file = run / "summary.json"
    published = (
        json.loads(summary_file.read_text(encoding="utf-8")) if summary_file.exists() else {}
    )
    version = f"v{manifest.get('metric_version', 1)}"
    out = {}
    for key, reps in cells.items():
        mean = fmean(r["compliant_per_s"][version] for r in reps)
        totals = {k: sum(r["compliant"][k] for r in reps) for k in reps[0]["compliant"]}
        out[key] = {
            "repetitions": sorted(reps, key=lambda r: r["rep"]),
            "offered": sum(r["offered"] for r in reps),
            "compliant": totals,
            "timeout": sum(r["timeout"] for r in reps),
            "mean_compliant_per_s": mean,
            "matches_report": (
                abs(published[key]["goodput_rps"][0] - mean) < 1e-9 if key in published else None
            ),
        }
    return out


def main(out_dir: str, runs: list[str]) -> int:
    result = {Path(r).name: audit(Path(r)) for r in runs}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "measurement_audit.json").write_text(json.dumps(result, indent=2) + "\n", "utf-8")
    lines = [
        "# Measurement audit: recomputed from raw records",
        "",
        "Separate code from the report renderer. `v1` is the metric the run was published with,",
        "`v2` rejects missing or impossible timing, `from schedule` also times TTFT and end-to-end",
        "from the planned arrival rather than the actual submission.",
        "",
        "| run | cell, target | offered | compliant v1 | v2 | from schedule | timeouts | "
        "compliant req/s | matches report |",
        "|---|---|--:|--:|--:|--:|--:|--:|---|",
    ]
    mismatched = 0
    for run, cells in result.items():
        for key, c in sorted(cells.items()):
            mismatched += c["matches_report"] is False
            g = c["compliant"]
            lines.append(
                f"| {run} | {key.replace('|', ', ')} | {c['offered']} | {g['v1']} | {g['v2']} | "
                f"{g['v2_timed_from_schedule']} | {c['timeout']} | "
                f"{c['mean_compliant_per_s']:.3f} | {c['matches_report']} |"
            )
    (out / "measurement_audit.md").write_text("\n".join(lines) + "\n", "utf-8")
    print(f"{sum(len(c) for c in result.values())} cells, {mismatched} mismatches")
    return 1 if mismatched else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
