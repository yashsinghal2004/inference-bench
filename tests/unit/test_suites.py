"""Every committed suite must parse and reference only things that exist."""

from pathlib import Path

import pytest

from inference_bench.bench.runner import load_suite
from inference_bench.config import GatewayConfig, load_plan

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "path", sorted((ROOT / "configs" / "suites").glob("*.yaml")), ids=lambda p: p.stem
)
def test_suite_is_consistent(path: Path) -> None:
    suite = load_suite(path)
    load_plan(ROOT / suite["plan"])
    for cell in suite["cells"]:
        assert (ROOT / suite["workload_dir"] / f"{cell['workload']}.jsonl").is_file()
        assert set(cell.get("targets", [])) <= set(suite["targets"])
    for entry in [*suite["targets"].values(), *suite["servers"].values()]:
        if "gateway" in entry:
            GatewayConfig(**entry["gateway"])
