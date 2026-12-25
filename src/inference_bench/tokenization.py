"""One templating path shared by every backend and the workload builder."""

from __future__ import annotations

from typing import Any


def load_tokenizer(model_path: str) -> Any:
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(model_path, local_files_only=True, trust_remote_code=False)


def prompt_ids(tokenizer: Any, messages: list[dict[str, str]]) -> list[int]:
    """Exact prompt token IDs after the model's chat template."""
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    ids: list[int] = tokenizer(text, add_special_tokens=False)["input_ids"]
    return ids
