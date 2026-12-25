"""Rebuild docs/img/batching.png and its table from saved per-request records.

python scripts/plot_batching.py results/<diagnose-run>
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from inference_bench.bench.report import load_run
from inference_bench.bench.stats import percentile, summarize, tpot
from inference_bench.config import SLO

ROOT = Path(__file__).resolve().parents[1]
SERIES = [
    ("default", "vLLM stock", "#f47230"),
    ("eager", "vLLM eager", "#00b894"),
    ("syncsched", "vLLM sync scheduling", "#6a4ce2"),
]


def main(diagnose: Path) -> None:
    manifest, grouped, specs = load_run(diagnose)
    slo = SLO(**manifest["plan"]["slo"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), dpi=150)
    rows = [
        "| variant | concurrency | requests | output tok/s | TPOT p50 ms |",
        "|---|--:|--:|--:|--:|",
    ]
    for target, label, colour in SERIES:
        points = []
        for (cell, name), reps in grouped.items():
            if name != target:
                continue
            records = [r for rep in reps for r in rep]
            summary = summarize(records, slo)
            step = percentile([v for r in records if (v := tpot(r)) is not None], 50)
            assert step is not None
            points.append(
                (
                    specs[cell]["concurrency"],
                    summary["output_tokens_per_s"],
                    step * 1000,
                    len(records),
                )
            )
        points.sort()
        x = [p[0] for p in points]
        for ax, column in zip(axes, (1, 2), strict=True):
            ax.plot(
                x,
                [p[column] for p in points],
                color=colour,
                linewidth=2,
                marker="o",
                markersize=8 if target == "default" else 6,
                label=label,
            )
        rows += [f"| {label} | {c} | {n} | {rate:.0f} | {ms:.0f} |" for c, rate, ms, n in points]
    for ax, title, unit in zip(
        axes,
        ("Total output throughput", "Time per output token, p50"),
        ("tokens/s", "ms"),
        strict=True,
    ):
        ax.set_title(title, loc="left", color="#191919", fontsize=11)
        ax.set_xlabel("concurrent requests", color="#666666")
        ax.set_ylabel(unit, color="#666666")
        ax.set_xticks([1, 2, 4])
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors="#666666")
    axes[0].legend(frameon=False, fontsize=8)
    fig.text(
        0.01,
        0.01,
        "Qwen2.5-0.5B-Instruct FP16 · GTX 1650 4 GB · 128 in / 64 out · 1 "
        "repetition, 8–16 requests per point · exploratory",
        fontsize=7,
        color="#666666",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    out = ROOT / "docs" / "img"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "batching.png")
    header = f"# Batched decode on this GPU\n\nSource: `results/{diagnose.name}/cells/`.\n\n"
    (out / "batching.md").write_text(
        header + "\n".join(rows) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
