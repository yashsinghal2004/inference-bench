"""Arrival schedules must be shared inside a paired comparison and nowhere else."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from inference_bench.bench.loadgen import poisson_arrivals
from inference_bench.bench.records import RequestRecord, write_records
from inference_bench.bench.report import check_records
from inference_bench.bench.schedule import (
    SCHEME,
    CellPlan,
    arrival_seed,
    audit_runs,
    audit_suites,
    pairing_problems,
    plan_cell,
    scheme_of,
)

CELL = {"name": "open-1.0", "mode": "open", "workload": "short", "rate": 1.0, "duration": 90}


def offsets(suite: dict, rep: int) -> list[float]:
    return poisson_arrivals(CELL["rate"], CELL["duration"], arrival_seed(suite, CELL, rep))


def suite(scheme: str, name: str, seeds: list[int], **extra: object) -> dict:
    return {
        "name": name,
        "experiment": name,
        "seed_scheme": scheme,
        "seeds": seeds,
        "order_seed": 7,
        "reps": len(seeds),
        **extra,
    }


def test_legacy_suites_keep_their_overlapping_seeds() -> None:
    """Historical behaviour, kept so that old suite files still mean what they meant."""
    original, confirm = {"seed": 1}, {"seed": 2}
    assert [arrival_seed(original, CELL, r) for r in range(3)] == [1, 2, 3]
    assert [arrival_seed(confirm, CELL, r) for r in range(3)] == [2, 3, 4]
    assert offsets(original, 1) == offsets(confirm, 0)
    assert offsets(original, 2) == offsets(confirm, 1)


def test_versioned_suites_have_disjoint_repetitions() -> None:
    original = suite(SCHEME, "a", [1001, 1002, 1003])
    confirm = suite(SCHEME, "b", [2001, 2002, 2003])
    all_runs = [tuple(offsets(s, r)) for s in (original, confirm) for r in range(3)]
    assert len(set(all_runs)) == 6


ITEMS = [{"id": f"p{i}", "max_tokens": 8, "messages": []} for i in range(32)]


def versioned(name: str = "a", seeds: tuple[int, ...] = (1001, 1002, 1003)) -> dict:
    return suite(SCHEME, name, list(seeds), targets={"R1": {}, "R3": {}})


def test_replay_is_identical_in_another_process_and_hash_seed() -> None:
    plan = plan_cell(versioned(), CELL, 0, ITEMS)
    code = (
        "from inference_bench.bench.schedule import plan_cell;"
        f"p=plan_cell({versioned()!r},{CELL!r},0,{ITEMS!r});"
        "print(p.schedule_sha256, p.workload_sha256)"
    )
    for hash_seed in ("1", "999"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        out = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True
        )
        assert out.stdout.split() == [plan.schedule_sha256, plan.workload_sha256]


def test_streams_are_independent_of_targets_order_and_cell_name() -> None:
    base = plan_cell(versioned(), CELL, 0, ITEMS)
    reordered = {**versioned(), "targets": {"R3": {}, "R1": {}}, "order_seed": 99}
    renamed = {**CELL, "name": "something-else", "targets": ["R3"]}
    assert plan_cell(reordered, renamed, 0, ITEMS) == base
    faster = plan_cell(versioned(), {**CELL, "rate": 2.0}, 0, ITEMS)
    assert faster.arrival_seed != base.arrival_seed
    assert [i["id"] for i in base.items[:8]] != [i["id"] for i in ITEMS[:8]]


def records_for(plan: CellPlan) -> list[RequestRecord]:
    return [
        RequestRecord(f"{item['id']}#{i}", scheduled=at)
        for i, (item, at) in enumerate(zip(plan.items, plan.offsets, strict=True))
    ]


def test_unmatched_targets_are_reported() -> None:
    plan = plan_cell(versioned(), CELL, 0, ITEMS)
    good = records_for(plan)
    other = records_for(plan_cell(versioned(), CELL, 1, ITEMS))
    swapped = records_for(plan)
    swapped[0].request_id, swapped[1].request_id = "zzz#0", swapped[1].request_id
    assert pairing_problems({"R1": good, "R3": records_for(plan)}, True) == []
    assert pairing_problems({"R1": good, "R3": good[::-1]}, True) == []
    assert "offered" in pairing_problems({"R1": good, "R3": other}, True)[0]
    assert "prompts" in pairing_problems({"R1": good, "R3": swapped}, True)[0]
    assert "missing" in pairing_problems({"R1": good, "R3": good[:5] + good[6:]}, True)[0]


def write_suite(root: Path, name: str, seeds: list[int], rate: float = 1.0) -> Path:
    (root / "w").mkdir(exist_ok=True)
    (root / "w" / "short.jsonl").write_text("".join(json.dumps(i) + "\n" for i in ITEMS))
    cell = {**CELL, "rate": rate}
    data = suite(SCHEME, name, seeds, workload_dir="w", cells=[cell])
    path = root / f"{name}.yaml"
    path.write_text(yaml.safe_dump(data))
    return path


def test_suite_audit_rejects_shared_seeds_and_empty_schedules(tmp_path) -> None:
    a = write_suite(tmp_path, "a", [1, 2])
    assert audit_suites(tmp_path, [a, write_suite(tmp_path, "b", [3, 4])])["problems"] == []
    shared = audit_suites(tmp_path, [a, write_suite(tmp_path, "c", [2, 5])])["problems"]
    assert any("base seed 2" in p for p in shared)
    assert any("identical arrival schedule" in p for p in shared)
    empty = audit_suites(tmp_path, [write_suite(tmp_path, "d", [9], rate=1e-9)])["problems"]
    assert empty == ["d/open-1.0/rep0 offers no requests"]


def test_wrong_scheme_or_duplicate_seeds_are_refused() -> None:
    with pytest.raises(ValueError, match="unknown seed_scheme"):
        scheme_of({"seed_scheme": "v0"})
    with pytest.raises(ValueError, match="distinct seed"):
        scheme_of(versioned(seeds=(5, 5, 6)))


def test_reports_refuse_missing_corrupt_or_altered_records(tmp_path) -> None:
    plan = plan_cell(versioned(), CELL, 0, ITEMS)
    (tmp_path / "cells").mkdir()
    entry = {
        "file": "cells/x.jsonl",
        "target": "R1",
        "cell": "open-1.0",
        "rep": 0,
        "spec": CELL,
        "offered": len(plan.items),
        "schedule_sha256": plan.schedule_sha256,
        "workload_sha256": plan.workload_sha256,
    }
    (tmp_path / "cells.json").write_text(json.dumps([entry]))
    path = tmp_path / "cells" / "x.jsonl"
    with pytest.raises(ValueError, match="missing records"):
        check_records(tmp_path)
    path.write_text('{"request_id": "a#0"')
    with pytest.raises(ValueError, match="corrupt records"):
        check_records(tmp_path)
    write_records(path, records_for(plan))
    assert check_records(tmp_path) == []
    altered = records_for(plan)
    altered[3].scheduled += 0.5
    write_records(path, altered)
    assert "arrival offsets differ" in check_records(tmp_path)[0]
    write_records(path, altered[:-1])
    assert "records" in check_records(tmp_path)[0]


def test_saved_runs_show_the_historical_overlap() -> None:
    results = Path(__file__).parents[2] / "results"
    runs = [results / "20261225T061623Z-gpu-core", results / "20261225T135242Z-gpu-confirm"]
    problems = [p for p in audit_runs(runs)["problems"] if "identical" in p]
    for rate in ("0.5", "1.0"):
        for old, new in ((1, 0), (2, 1)):
            assert any(
                f"gpu-core/open-{rate}/rep{old}" in p and f"gpu-confirm/open-{rate}/rep{new}" in p
                for p in problems
            )
