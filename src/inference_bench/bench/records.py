"""One record per offered request. Every table in a report is rebuilt from these."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

STATUSES = ("completed", "rejected", "timeout", "failed", "cancelled", "dropped")


@dataclass
class RequestRecord:
    request_id: str
    category: str = ""
    scheduled: float = 0.0  # seconds on the run's monotonic clock
    submitted: float | None = None
    first_content: float | None = None
    last_content: float | None = None
    done: float = 0.0
    status: str = "failed"
    http_status: int | None = None
    error: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    finish_reason: str | None = None
    queue_wait: float | None = None
    chunk_gaps: list[float] = field(default_factory=list)
    text: str | None = None


def write_records(path: Path, records: Iterable[RequestRecord]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(asdict(record)) + "\n")


def read_records(path: Path) -> list[RequestRecord]:
    with path.open(encoding="utf-8") as handle:
        return [RequestRecord(**json.loads(line)) for line in handle if line.strip()]
