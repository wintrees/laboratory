"""HTTP JSON helper with requests-or-urllib fallback."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def get_json(url: str, *, params: dict[str, str] | None = None, timeout_sec: int = 20) -> dict[str, Any]:
    """GET JSON with optional query params.

    Uses requests if available; falls back to urllib otherwise.
    """
    if params:
        query = urlencode(params)
        url = f"{url}?{query}"

    try:
        import requests  # type: ignore

        response = requests.get(url, timeout=timeout_sec)
        response.raise_for_status()
        payload = response.json()
        return payload if isinstance(payload, dict) else {}
    except ModuleNotFoundError:
        req = Request(url, method="GET")
        with urlopen(req, timeout=timeout_sec) as resp:
            body = resp.read().decode("utf-8")
        parsed = json.loads(body)
        return parsed if isinstance(parsed, dict) else {}
