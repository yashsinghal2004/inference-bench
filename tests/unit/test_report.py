import pytest

from inference_bench.bench.report import compute_device, run_banner
from inference_bench.bench.runner import require_memory


@pytest.mark.parametrize(
    ("kind", "expected"),
    [("vllm", "GTX"), ("transformers-cpu", "CPU only"), ("fixture", "no model")],
)
def test_device_label_follows_the_backend_not_the_host(kind: str, expected: str) -> None:
    manifest = {
        "suite": {"servers": {"s": {"type": kind}}},
        "host": {"gpu": "GTX 1650, 4096 MiB", "cpu": "i5"},
    }
    assert expected in compute_device(manifest)


def test_only_simulated_runs_are_called_simulated() -> None:
    done = {"finished_utc": "x"}
    assert "SIMULATED" in run_banner({"kind": "simulated", **done})
    assert run_banner({"kind": "genuine", **done}) == ""
    pilot = run_banner({"kind": "smoke", **done})
    assert "PILOT" in pilot and "SIMULATED" not in pilot
    assert "PARTIAL" in run_banner({"kind": "genuine"})


@pytest.mark.parametrize(
    ("spec", "message"),
    [({"min_free_vram_mib": 3000}, "VRAM"), ({"min_free_ram_mib": 4000}, "RAM free")],
)
def test_servers_do_not_start_under_memory_pressure(spec: dict, message: str) -> None:
    gpu = {"vram_used_mib": 2000.0, "vram_total_mib": 4096.0}
    with pytest.raises(RuntimeError, match=message):
        require_memory(spec, "s", gpu, ram_available_mib=1000.0)
    require_memory({}, "s", gpu, ram_available_mib=1.0)


def test_container_servers_are_gated_on_memory_inside_the_docker_vm() -> None:
    spec = {"min_free_ram_mib": 800, "min_free_vm_mib": 3000}
    require_memory(spec, "vllm", {}, ram_available_mib=1200, vm_available_mib=7000)
    with pytest.raises(RuntimeError, match="Docker VM"):
        require_memory(spec, "vllm", {}, ram_available_mib=1200, vm_available_mib=2500)
    with pytest.raises(RuntimeError, match="RAM free"):
        require_memory(spec, "vllm", {}, ram_available_mib=500, vm_available_mib=7000)
