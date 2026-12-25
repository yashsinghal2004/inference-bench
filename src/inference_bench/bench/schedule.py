"""Which arrival times, prompts and execution order each cell receives, and checks on them.

Two seed schemes:

* legacy (no `seed_scheme` in the suite): arrivals use `suite seed + repetition`, prompts are
  taken in file order. Suites with seeds 1 and 2 therefore share two of three schedules. Kept
  unchanged so that historical suite files still mean what they meant.
* `sha256-cell-v1`: each repetition has its own declared base seed, and arrivals, prompt
  order and execution order use separate streams derived from it. A cell's stream depends on
  its load definition, never on the target, so every policy in a comparison gets the same
  prompts at the same times.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .loadgen import poisson_arrivals
from .records import RequestRecord, read_records
from .workload import load_workload

SCHEME = "sha256-cell-v1"
TINY = 10


def scheme_of(suite: dict[str, Any]) -> str:
    scheme = suite.get("seed_scheme", "legacy")
    if scheme not in ("legacy", SCHEME):
        raise ValueError(f"unknown seed_scheme: {scheme}")
    if scheme == SCHEME:
        seeds = suite.get("seeds") or []
        if len(seeds) != suite["reps"] or len(set(seeds)) != len(seeds):
            raise ValueError(f"suite {suite.get('name')}: need one distinct seed per repetition")
        if "order_seed" not in suite or "experiment" not in suite:
            raise ValueError(f"suite {suite.get('name')}: needs order_seed and experiment")
    return str(scheme)


def cell_key(cell: dict[str, Any]) -> str:
    """The load definition only. Names and targets do not change what is offered."""
    fields: dict[str, Any] = {"mode": cell["mode"], "workload": cell["workload"]}
    if cell["mode"] == "open":
        fields |= {"rate": float(cell["rate"]), "duration": float(cell["duration"])}
    else:
        fields |= {"concurrency": cell["concurrency"], "requests": cell["requests"]}
    return json.dumps(fields, sort_keys=True)


def derive(base: int, stream: str, key: str) -> int:
    """Stable across processes and platforms, unlike hash()."""
    text = json.dumps([SCHEME, stream, base, key])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def arrival_seed(suite: dict[str, Any], cell: dict[str, Any], rep: int) -> int:
    if scheme_of(suite) == "legacy":
        return int(suite["seed"]) + rep
    return derive(suite["seeds"][rep], "arrivals", cell_key(cell))


def order_rng(suite: dict[str, Any]) -> random.Random:
    if scheme_of(suite) == "legacy":
        return random.Random(suite["seed"])
    return random.Random(derive(suite["order_seed"], "order", suite["name"]))


def fingerprint(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def config_fingerprint(suite: dict[str, Any], target: str) -> str:
    spec = suite["targets"][target]
    return fingerprint({"target": spec, "server": suite["servers"][spec["server"]]})


@dataclass(frozen=True)
class CellPlan:
    items: list[dict[str, Any]]  # exactly the requests to offer, in order
    offsets: list[float]  # empty for closed loop
    arrival_seed: int | None

    @property
    def schedule_sha256(self) -> str:
        return fingerprint(self.offsets)

    @property
    def workload_sha256(self) -> str:
        return fingerprint([item["id"] for item in self.items])


def plan_cell(
    suite: dict[str, Any], cell: dict[str, Any], rep: int, items: Sequence[dict[str, Any]]
) -> CellPlan:
    if not items:
        raise ValueError(f"workload {cell['workload']} is empty")
    legacy = scheme_of(suite) == "legacy"
    pool = list(items)
    if not legacy:
        rng = random.Random(derive(suite["seeds"][rep], "workload", cell_key(cell)))
        rng.shuffle(pool)
    if cell["mode"] == "closed":
        count = cell["requests"]
        start = rep * count if legacy else 0
        chosen = [pool[(start + i) % len(pool)] for i in range(count)]
        return CellPlan(chosen, [], None)
    seed = arrival_seed(suite, cell, rep)
    offsets = poisson_arrivals(cell["rate"], cell["duration"], seed)
    return CellPlan([pool[i % len(pool)] for i in range(len(offsets))], offsets, seed)


def issued(records: Sequence[RequestRecord]) -> list[tuple[int, str, float]]:
    """(index, prompt id, scheduled offset) in issue order, from `id#index` request ids."""
    rows = []
    for record in records:
        item, _, index = record.request_id.rpartition("#")
        rows.append((int(index), item, record.scheduled))
    return sorted(rows)


def pairing_problems(targets: dict[str, Sequence[RequestRecord]], open_loop: bool) -> list[str]:
    """Compared targets must have been offered the same prompts, in order, at the same times."""
    problems = []
    seen: dict[str, list[tuple[int, str, float]]] = {}
    for target, records in targets.items():
        rows = issued(records)
        if [r[0] for r in rows] != list(range(len(rows))):
            problems.append(f"{target}: request indexes are missing or repeated")
        seen[target] = rows
    if not seen:
        return problems
    first, reference = next(iter(seen.items()))
    for target, rows in list(seen.items())[1:]:
        if len(rows) != len(reference):
            problems.append(f"{target} offered {len(rows)} requests, {first} {len(reference)}")
        elif [r[1] for r in rows] != [r[1] for r in reference]:
            problems.append(f"{target} and {first} received different prompts or order")
        elif open_loop and [r[2] for r in rows] != [r[2] for r in reference]:
            problems.append(f"{target} and {first} had different arrival offsets")
    return problems


def _collisions(rows: list[dict[str, Any]]) -> list[str]:
    """Identical non-empty schedules in different (run, repetition, cell) slots."""
    slots: dict[str, list[str]] = {}
    for row in rows:
        if row["requests"]:
            slots.setdefault(row["schedule_sha256"], []).append(row["slot"])
    return [
        f"identical arrival schedule in {' and '.join(sorted(found))}"
        for found in slots.values()
        if len(found) > 1
    ]


def _empties(rows: list[dict[str, Any]]) -> list[str]:
    return [f"{row['slot']} offers no requests" for row in rows if not row["requests"]]


def audit_suites(root: Path, suite_paths: Sequence[Path]) -> dict[str, Any]:
    """Generate every planned open-loop schedule without loading a model, and check them.

    The suites passed together are declared independent of one another. Suites of one
    `experiment` may share base seeds (they split its load levels); different ones may not.
    """
    rows: list[dict[str, Any]] = []
    problems: list[str] = []
    owners: dict[int, set[str]] = {}
    names: set[str] = set()
    for path in suite_paths:
        suite = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        name = suite["name"]
        if name in names:
            problems.append(f"suite {name} listed twice")
        names.add(name)
        if scheme_of(suite) == "legacy":
            experiment = name
            bases = [int(suite["seed"]) + rep for rep in range(suite["reps"])]
        else:
            experiment, bases = suite["experiment"], suite["seeds"]
        for base in bases:
            owners.setdefault(base, set()).add(experiment)
        for cell in suite["cells"]:
            workload = root / suite["workload_dir"] / f"{cell['workload']}.jsonl"
            items = load_workload(workload)
            ids = [item["id"] for item in items]
            if len(set(ids)) != len(ids):
                problems.append(f"{workload.as_posix()}: prompt ids are not unique")
            for rep in range(suite["reps"]):
                plan = plan_cell(suite, cell, rep, items)
                if cell["mode"] != "open":
                    continue
                rows.append(
                    {
                        "slot": f"{name}/{cell['name']}/rep{rep}",
                        "base_seed": bases[rep],
                        "arrival_seed": plan.arrival_seed,
                        "requests": len(plan.offsets),
                        "schedule_sha256": plan.schedule_sha256,
                        "workload_sha256": plan.workload_sha256,
                    }
                )
    problems += [
        f"base seed {base} is used by independent experiments: {', '.join(sorted(used))}"
        for base, used in sorted(owners.items())
        if len(used) > 1
    ]
    problems += _empties(rows) + _collisions(rows)
    tiny = [f"{r['slot']}: only {r['requests']} requests" for r in rows if 0 < r["requests"] < TINY]
    return {"schedules": rows, "problems": problems, "warnings": tiny}


def audit_runs(run_dirs: Sequence[Path]) -> dict[str, Any]:
    """The same checks on the arrival offsets actually requested by saved runs."""
    rows: list[dict[str, Any]] = []
    problems: list[str] = []
    for run in map(Path, run_dirs):
        cells = json.loads((run / "cells.json").read_text(encoding="utf-8"))
        grouped: dict[tuple[str, int], dict[str, Sequence[RequestRecord]]] = {}
        for entry in cells:
            if entry["spec"]["mode"] != "open":
                continue
            key = (entry["cell"], entry["rep"])
            grouped.setdefault(key, {})[entry["target"]] = read_records(run / entry["file"])
        for (cell, rep), targets in sorted(grouped.items()):
            slot = f"{run.name}/{cell}/rep{rep}"
            problems += [f"{slot}: {p}" for p in pairing_problems(targets, open_loop=True)]
            offsets = [row[2] for row in issued(next(iter(targets.values())))]
            rows.append(
                {
                    "slot": slot,
                    "requests": len(offsets),
                    "schedule_sha256": fingerprint(offsets),
                }
            )
    problems += _empties(rows) + _collisions(rows)
    return {"schedules": rows, "problems": problems, "warnings": []}
