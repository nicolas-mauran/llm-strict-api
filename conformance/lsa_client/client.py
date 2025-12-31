from __future__ import annotations

from typing import Any, Optional

import requests


class LSAClient:
    def __init__(
        self,
        base_url: str,
        default_headers: Optional[dict[str, str]] = None,
        timeouts: tuple[float, float] = (5.0, 30.0),
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.default_headers = dict(default_headers or {})
        self.timeouts = timeouts

    def _url(self, path: str) -> str:
        if not path.startswith("/"):
            path = "/" + path
        return f"{self.base_url}{path}"

    def get(self, path: str, *, headers: Optional[dict[str, str]] = None) -> requests.Response:
        merged = dict(self.default_headers)
        if headers:
            merged.update(headers)
        return self.session.get(self._url(path), headers=merged, timeout=self.timeouts)

    def get_json(self, path: str, *, headers: Optional[dict[str, str]] = None) -> requests.Response:
        merged = {"Accept": "application/json"}
        if headers:
            merged.update(headers)
        return self.get(path, headers=merged)

    def post_json(
        self,
        path: str,
        body: dict[str, Any],
        *,
        headers: Optional[dict[str, str]] = None,
        stream: bool = False,
    ) -> requests.Response:
        merged: dict[str, str] = {"Content-Type": "application/json", "Accept": "application/json"}
        if headers:
            merged.update(headers)
        merged = {**self.default_headers, **merged}
        return self.session.post(
            self._url(path),
            json=body,
            headers=merged,
            stream=stream,
            timeout=self.timeouts,
        )

    def post_raw(
        self,
        path: str,
        raw_body: str,
        *,
        headers: Optional[dict[str, str]] = None,
        stream: bool = False,
    ) -> requests.Response:
        merged: dict[str, str] = {"Content-Type": "application/json", "Accept": "application/json"}
        if headers:
            merged.update(headers)
        merged = {**self.default_headers, **merged}
        return self.session.post(
            self._url(path),
            data=raw_body.encode("utf-8"),
            headers=merged,
            stream=stream,
            timeout=self.timeouts,
        )

