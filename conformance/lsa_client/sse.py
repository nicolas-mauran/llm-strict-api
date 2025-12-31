from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, List

import requests


@dataclass(frozen=True)
class SSEEvent:
    data: str
    raw_data_line: str


def iter_sse_events_strict(response: requests.Response, *, max_events: int = 10_000) -> Iterator[SSEEvent]:
    """
    Strict SSE parser for LSA Core v0.1 framing rules:
    - Each SSE event MUST be a single `data:` line followed by a blank line.
    - No other SSE fields are permitted (event/id/retry).
    - The JSON payload MUST be emitted as a single line (no multi-line data).
    """
    event_lines: List[str] = []
    event_count = 0

    for line in response.iter_lines(decode_unicode=True):
        if line == "":
            if not event_lines:
                raise ValueError("Invalid SSE framing: empty event (blank line without preceding data line).")
            event_count += 1
            if event_count > max_events:
                raise ValueError(f"Exceeded max SSE events ({max_events}).")

            if len(event_lines) != 1:
                raise ValueError(
                    "Invalid SSE framing: event MUST contain exactly one line "
                    f"(got {len(event_lines)} lines: {event_lines!r})."
                )

            data_line = event_lines[0]
            if not data_line.startswith("data:"):
                raise ValueError(f"Invalid SSE framing: expected 'data:' line, got: {data_line!r}")

            payload = data_line[len("data:") :]
            if payload.startswith(" "):
                payload = payload[1:]

            if payload == "":
                raise ValueError("Invalid SSE framing: empty data payload.")

            yield SSEEvent(data=payload, raw_data_line=data_line)
            event_lines = []
            continue

        event_lines.append(line)

    if event_lines:
        raise ValueError("Invalid SSE framing: stream ended without a terminating blank line for the last event.")

