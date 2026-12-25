"""Original synthetic workloads with exact template token counts and stable IDs."""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..tokenization import load_tokenizer, prompt_ids

SUBJECTS = [
    "the warehouse",
    "our billing team",
    "the night shift",
    "a field engineer",
    "the library",
    "a gardener",
    "the ferry operator",
    "a museum guide",
]
VERBS = [
    "reviewed",
    "scheduled",
    "repaired",
    "catalogued",
    "measured",
    "delayed",
    "approved",
    "packed",
]
OBJECTS = [
    "the spare pumps",
    "a water sample",
    "the invoice batch",
    "two old maps",
    "the loading ramp",
    "a seed order",
    "the route sheet",
    "a heating panel",
]
ENDINGS = [
    "before noon",
    "after the storm",
    "without comment",
    "for the second time",
    "near the harbour",
    "during the audit",
    "last Tuesday",
    "with a short note",
]
QUESTION = "Summarise the notes above in a few sentences."


def filler(rng: random.Random, sentences: int) -> str:
    return " ".join(
        f"{rng.choice(SUBJECTS).capitalize()} {rng.choice(VERBS)} "
        f"{rng.choice(OBJECTS)} {rng.choice(ENDINGS)}."
        for _ in range(sentences)
    )


def fit(count: Callable[[str], int], head: str, rng: random.Random, tail: str, target: int) -> str:
    """Build `head + notes + tail` whose templated length is as close to `target` as possible."""
    words = filler(rng, target // 6 + 4).split()

    def build(n: int, pad: int) -> str:
        return f"{head}\n{' '.join(words[:n])}{' the' * pad}\n{tail}"

    low, high = 0, len(words)
    while low < high:  # largest word count not exceeding the target
        mid = (low + high + 1) // 2
        if count(build(mid, 0)) <= target:
            low = mid
        else:
            high = mid - 1
    pad = 0
    while count(build(low, pad)) < target:
        pad += 1
    return build(low, pad)


def common_prefix(a: list[int], b: list[int]) -> int:
    n = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        n += 1
    return n


def build_workloads(model_path: str, out_dir: Path, seed: int, size: int = 256) -> dict[str, Any]:
    tokenizer = load_tokenizer(model_path)

    def count(content: str) -> int:
        return len(prompt_ids(tokenizer, [{"role": "user", "content": content}]))

    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    shared = f"Shared site handbook (seed {seed}).\n{filler(rng, 40)}"

    def item(kind: str, index: int, content: str, max_tokens: int) -> dict[str, Any]:
        return {
            "id": f"{kind}-s{seed}-{index:03d}",
            "category": kind,
            "messages": [{"role": "user", "content": content}],
            "prompt_tokens": count(content),
            "max_tokens": max_tokens,
        }

    def tag() -> str:
        return f"Ref {rng.getrandbits(48):012x}."

    sets: dict[str, list[dict[str, Any]]] = {}
    for kind, target in (("short", 128), ("long", 512)):
        sets[kind] = [
            item(kind, i, fit(count, tag(), rng, QUESTION, target), 64) for i in range(size)
        ]
    sets["mixed"] = [sets["short" if i % 2 == 0 else "long"][i] for i in range(size)]
    sets["repeated"] = [
        item("repeated", i, fit(count, f"{shared}\n{tag()}", rng, QUESTION, 512), 64)
        for i in range(size)
    ]
    # Matched control: same lengths and layout, but the first tokens differ per request.
    sets["unique"] = [
        item("unique", i, fit(count, f"{tag()}\n{shared}", rng, QUESTION, 512), 64)
        for i in range(size)
    ]

    manifest: dict[str, Any] = {"seed": seed, "model_path_name": Path(model_path).name}
    for name, items in sets.items():
        path = out_dir / f"{name}.jsonl"
        path.write_text(
            "".join(json.dumps(i) + "\n" for i in items), encoding="utf-8", newline="\n"
        )
        ids = [prompt_ids(tokenizer, i["messages"]) for i in items]
        overlaps = [common_prefix(ids[0], other) for other in ids[1:]]
        lengths = [len(x) for x in ids]
        manifest[name] = {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "count": len(items),
            "prompt_tokens_min": min(lengths),
            "prompt_tokens_max": max(lengths),
            "shared_prefix_tokens_min": min(overlaps),
            "shared_prefix_tokens_max": max(overlaps),
        }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return manifest


def load_workload(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]
