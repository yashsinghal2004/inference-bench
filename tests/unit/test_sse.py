import json

import pytest

from inference_bench.sse import DONE, SSEDecoder, encode_event


def test_every_byte_split_of_multibyte_stream_decodes_identically() -> None:
    wire = encode_event({"text": "héllo 🚀"}) + b": keepalive\r\n\r\ndata: [DONE]\r\n\r\n"
    for cut in range(len(wire) + 1):
        decoder = SSEDecoder()
        events = decoder.feed(wire[:cut]) + decoder.feed(wire[cut:])
        assert [json.loads(events[0])["text"], events[1]] == ["héllo 🚀", DONE], cut


def test_unterminated_event_is_not_emitted() -> None:
    assert SSEDecoder().feed(b"data: partial\n") == []


def test_invalid_utf8_raises() -> None:
    with pytest.raises(ValueError):
        SSEDecoder().feed(b"data: \xff\n\n")


def test_oversized_line_is_rejected() -> None:
    with pytest.raises(ValueError):
        SSEDecoder(max_buffer_chars=16).feed(b"data: " + b"x" * 64)
