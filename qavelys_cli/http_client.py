from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class HttpResponse:
    status: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> dict[str, object]:
        value = json.loads(self.body.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Expected a JSON object")
        return value


def request(
    url: str,
    *,
    timeout: float,
    headers: dict[str, str] | None = None,
) -> HttpResponse:
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"User-Agent": "qavelys-qa/0.1", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:  # nosec B310
            return HttpResponse(
                status=response.status,
                headers={key.lower(): value for key, value in response.headers.items()},
                body=response.read(),
            )
    except urllib.error.HTTPError as exc:
        return HttpResponse(
            status=exc.code,
            headers={key.lower(): value for key, value in exc.headers.items()},
            body=exc.read(),
        )
