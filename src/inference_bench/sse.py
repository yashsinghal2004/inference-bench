"""Incremental Server-Sent Events decoding, safe against arbitrary network fragmentation."""

from __future__ import annotations

import codecs
import json
from typing import Any

DONE = "[DONE]"


class SSEDecoder:
    """Feed raw bytes, get back complete `data:` payloads.

    Chunks may split a line, a CRLF pair or a multi-byte UTF-8 character; all are buffered.
    """

    def __init__(self, max_buffer_chars: int = 1_000_000) -> None:
        self._utf8 = codecs.getincrementaldecoder("utf-8")(errors="strict")
        self._buffer = ""
        self._data: list[str] = []
        self._max = max_buffer_chars

    def feed(self, chunk: bytes) -> list[str]:
        self._buffer += self._utf8.decode(chunk)
        if len(self._buffer) > self._max:
            raise ValueError("SSE line exceeds buffer limit")
        events: list[str] = []
        while True:
            newline = self._buffer.find("\n")
            if newline < 0:
                return events
            line = self._buffer[:newline].removesuffix("\r")
            self._buffer = self._buffer[newline + 1 :]
            if line == "":
                if self._data:
                    events.append("\n".join(self._data))
                    self._data = []
            elif line.startswith("data:"):
                self._data.append(line[5:].removeprefix(" "))
            # comments (":") and other fields (event:, id:, retry:) are ignored


def encode_event(payload: dict[str, Any] | str) -> bytes:
    body = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    return f"data: {body}\n\n".encode()
