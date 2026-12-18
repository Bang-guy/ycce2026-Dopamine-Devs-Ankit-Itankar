"""Shared HTTP client error-mapping helper for PC 2 and PC 3 gateways."""

from __future__ import annotations

from typing import Any, Optional

import httpx
from fastapi import HTTPException, status


async def request_engine_json(
    client: httpx.AsyncClient,
    engine_label: str,
    base_url: str,
    method: str,
    path: str,
    json_body: Optional[dict[str, Any]] = None,
) -> Any:
    """Send an HTTP JSON request to a local/LAN engine with explicit error mapping."""
    try:
        resp = await client.request(method, path, json=json_body)
    except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{engine_label} unreachable at {base_url}: {type(exc).__name__}",
        ) from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"{engine_label} timed out at {base_url}{path}.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{engine_label} unreachable at {base_url}: {type(exc).__name__}",
        ) from exc

    if resp.status_code == 404:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{engine_label} resource not found at {path}: {resp.text}",
        )
    if resp.status_code == 422:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{engine_label} rejected request: {resp.text}",
        )
    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{engine_label} returned HTTP {resp.status_code}.",
        )

    try:
        return resp.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{engine_label} returned invalid JSON.",
        ) from exc
