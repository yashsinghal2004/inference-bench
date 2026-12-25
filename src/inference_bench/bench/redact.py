"""Remove the user's home directory (and so their account name) from saved artifacts."""

from __future__ import annotations

from pathlib import Path

TEXT_SUFFIXES = {".json", ".jsonl", ".txt", ".md"}


def redact(text: str, home: str) -> str:
    """Handles plain, JSON-escaped and forward-slash spellings of the same path."""
    forward = home.replace("\\", "/")
    for variant in (home.replace("\\", "\\\\"), home, forward):
        if variant:
            text = text.replace(variant, "~")
    return text


def redact_tree(root: Path, home: str | None = None) -> int:
    home = home or str(Path.home())
    changed = 0
    for path in root.rglob("*"):
        if path.is_file() and path.suffix in TEXT_SUFFIXES:
            raw = path.read_bytes().decode("utf-8", errors="replace")
            clean = redact(raw, home)
            if clean != raw:
                path.write_bytes(clean.encode("utf-8"))
                changed += 1
    return changed
