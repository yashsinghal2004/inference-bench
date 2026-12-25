"""Profile one prefill and a few decode steps on the CPU, FP32 and int8.

Separate from timing runs: the profiler adds overhead, so read the shares, not the totals.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM

from inference_bench.engines.transformers_engine import quantize_linear_int8

ROOT = Path(__file__).parents[1]
DECODE_STEPS = 16


def profile(model: torch.nn.Module) -> list[str]:
    ids = torch.arange(100, 228).unsqueeze(0)  # 128 arbitrary valid token ids
    lines = []
    with torch.inference_mode():
        model(input_ids=ids, logits_to_keep=1)  # warm-up, not profiled
        for phase in ("prefill", "decode"):
            past = model(input_ids=ids, use_cache=True, logits_to_keep=1).past_key_values
            with torch.profiler.profile() as trace:
                if phase == "prefill":
                    model(input_ids=ids, use_cache=True, logits_to_keep=1)
                else:
                    for _ in range(DECODE_STEPS):
                        past = model(
                            input_ids=ids[:, :1], past_key_values=past, use_cache=True
                        ).past_key_values
            table = trace.key_averages().table(sort_by="self_cpu_time_total", row_limit=8)
            lines += [f"### {phase}", "", "```", table.rstrip(), "```", ""]
    return lines


def main() -> int:
    torch.set_num_threads(6)
    path = ROOT / "models" / "qwen2.5-0.5b-instruct"
    model = AutoModelForCausalLM.from_pretrained(
        path, dtype=torch.float32, local_files_only=True, trust_remote_code=False
    ).eval()
    out = ["# CPU operator profile (128-token prefill; 16 decode steps)", ""]
    out += ["Profiler overhead included; compare shares, not absolute times.", ""]
    out += [f"torch {torch.__version__}, 6 threads.", "", "## FP32", "", *profile(model)]
    quantize_linear_int8(torch, model)
    out += ["## int8 dynamic", "", *profile(model)]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = ROOT / "results" / f"{stamp}-cpu-profile"
    target.mkdir(parents=True)
    (target / "profile.md").write_text("\n".join(out), encoding="utf-8")
    print(target / "profile.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
