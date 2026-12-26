"""Why did dynamic int8 score 0/24? Compare it with FP32 on the same inputs.

Checks the shared setup, lists converted layers, compares first-token logits, and runs the
unchanged quality suite on FP32, all-linear int8 (the rejected configuration) and one selective
variant that keeps `lm_head` in FP32. Writes results/<stamp>-int8-diagnosis/. CPU only.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from inference_bench.bench import quality
from inference_bench.bench.redact import redact_tree
from inference_bench.config import MODEL_REVISION
from inference_bench.tokenization import load_tokenizer, prompt_ids

ROOT = Path(__file__).resolve().parents[1]
MODEL = str(ROOT / "models" / "qwen2.5-0.5b-instruct")
DIAGNOSTIC = 6


def load(torch: Any, skip: tuple[str, ...] | None) -> tuple[Any, list[str]]:
    """skip=None keeps FP32; otherwise quantize every Linear whose name is not in `skip`."""
    from transformers import AutoModelForCausalLM

    model = AutoModelForCausalLM.from_pretrained(
        MODEL, dtype=torch.float32, local_files_only=True, trust_remote_code=False
    ).eval()
    if skip is None:
        return model, []
    names = [
        name
        for name, module in model.named_modules()
        if isinstance(module, torch.nn.Linear) and name not in skip
    ]
    torch.backends.quantized.engine = "onednn"
    torch.ao.quantization.quantize_dynamic(model, set(names), dtype=torch.qint8, inplace=True)
    return model, names


def generate(torch: Any, model: Any, tokenizer: Any, ids: list[int], limit: int) -> str:
    eos = model.generation_config.eos_token_id
    stop = set(eos if isinstance(eos, list) else [eos])
    step, past, out = torch.tensor([ids]), None, []
    with torch.inference_mode():
        for _ in range(limit):
            result = model(input_ids=step, past_key_values=past, use_cache=True, logits_to_keep=1)
            past, token = result.past_key_values, int(torch.argmax(result.logits[0, -1]))
            if token in stop:
                break
            out.append(token)
            step = torch.tensor([[token]])
    return str(tokenizer.decode(out, skip_special_tokens=True))


def main() -> int:
    import torch

    torch.set_num_threads(6)
    out = ROOT / "results" / f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-int8-diagnosis"
    out.mkdir(parents=True)
    tokenizer = load_tokenizer(MODEL)
    tasks = quality.tasks()
    encoded = [prompt_ids(tokenizer, t["messages"]) for t in tasks]
    report: dict[str, Any] = {
        "model_revision": MODEL_REVISION,
        "torch": torch.__version__,
        "one_prompt_per_call_no_padding": True,
        "variants": {},
    }
    reference: list[Any] = []
    for name, skip in (
        ("fp32", None),
        ("int8_all_linear", ()),
        ("int8_keep_lm_head", ("lm_head",)),
    ):
        model, converted = load(torch, skip)
        with torch.inference_mode():
            logits = [
                model(input_ids=torch.tensor([ids]), logits_to_keep=1).logits[0, -1].float()
                for ids in encoded[:DIAGNOSTIC]
            ]
        reference = reference or logits
        cos = torch.nn.functional.cosine_similarity
        results = []
        for task, ids in zip(tasks, encoded, strict=True):
            answer = generate(torch, model, tokenizer, ids, task["max_tokens"])
            results.append({**quality.grade(task, answer), "answer": answer})
        report["variants"][name] = {
            "training_mode": model.training,
            "converted_layers": len(converted),
            "converted_names_sample": converted[:8] + converted[-2:],
            "first_token_logits": [
                {
                    "cosine_to_fp32": round(float(cos(a, b, dim=0)), 4),
                    "same_top1": int(a.argmax()) == int(b.argmax()),
                }
                for a, b in zip(logits, reference, strict=True)
            ],
            "score": quality.score(results),
            "results": results,
        }
        print(name, report["variants"][name]["score"], flush=True)
        (out / "diagnosis.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        del model
    redact_tree(out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
