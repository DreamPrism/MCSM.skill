from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import httpx

from .config import PanelRef
from .errors import ApiError


DEFAULT_HEADERS = {
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/json; charset=utf-8",
}


class McsmClient:
    def __init__(
        self,
        panel: PanelRef,
        *,
        timeout: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.panel = panel
        self._client = httpx.Client(
            base_url=panel.url,
            timeout=timeout,
            headers={**DEFAULT_HEADERS, "x-request-api-key": panel.api_key},
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "McsmClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, Any] | None = None,
        body: Any = None,
        envelope: bool = True,
    ) -> Any:
        method = method.upper()
        try:
            response = self._client.request(method, path, params=_clean(query), json=body)
        except httpx.TimeoutException as exc:
            raise ApiError("连接超时", method=method, path=path) from exc
        except httpx.RequestError as exc:
            raise ApiError(f"请求失败: {exc}", method=method, path=path) from exc
        if response.status_code >= 400:
            raise ApiError(
                f"HTTP {response.status_code}: {_short_body(response)}",
                http_status=response.status_code,
                method=method,
                path=path,
            )
        if not envelope:
            return _parse_response(response)
        payload = _parse_response(response)
        if not isinstance(payload, dict) or "status" not in payload:
            raise ApiError("响应格式不是 MCSManager envelope", method=method, path=path)
        status = payload.get("status")
        if status != 200:
            message = payload.get("message") or payload.get("msg") or payload.get("data") or f"API status {status}"
            raise ApiError(str(message), status=status, method=method, path=path)
        return payload.get("data")

    def get(self, path: str, **kwargs: Any) -> Any:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> Any:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> Any:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> Any:
        return self.request("DELETE", path, **kwargs)


def _clean(query: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not query:
        return None
    return {k: v for k, v in query.items() if v is not None}


def _parse_response(response: httpx.Response) -> Any:
    try:
        return response.json()
    except json.JSONDecodeError as exc:
        raise ApiError("响应不是 JSON", http_status=response.status_code) from exc


def _short_body(response: httpx.Response) -> str:
    text = response.text.strip().replace("\n", " ")
    return text[:200] if text else response.reason_phrase
