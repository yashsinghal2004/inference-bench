"""Runner -> records -> report, end to end, with the simulated backend."""

import json
from pathlib import Path

from inference_bench.bench.report import build_report
from inference_bench.bench.runner import Run

ROOT = Path(__file__).resolve().parents[2]


def test_simulated_suite_produces_a_labelled_report(tmp_path) -> None:
    run = Run(ROOT, ROOT / "configs" / "suites" / "fixture.yaml", "", results=tmp_path)
    directory = run.execute()
    assert not [e for e in run.events if e["event"] == "group_failed"]
    report = build_report(directory).read_text(encoding="utf-8")
    assert "SIMULATED RUN" in report
    assert (directory / "goodput_vs_load.png").stat().st_size > 1000
    cells = json.loads((directory / "cells.json").read_text())
    assert len(cells) == 3 and all((directory / c["file"]).stat().st_size for c in cells)
