"""Health and LAN connectivity inspection endpoint."""

from __future__ import annotations

import time
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.dependencies import get_app_settings, get_db
from backend.schemas.common import DatabaseHealth, EngineHealth, HealthResponse

router = APIRouter(tags=["health"])


async def _probe_http_engine(
    mode: str,
    base_url: str,
    timeout_sec: float,
    startup_error: Optional[str] = None,
) -> EngineHealth:
    """Probe an HTTP engine (local or remote LAN) without failing PC 1 /api/health."""
    probe_url = f"{base_url}/health"
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=min(timeout_sec, 2.0)) as client:
            resp = await client.get(probe_url)
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        reachable = resp.status_code < 500
        detail = (
            "Connected locally on PC 1"
            if mode == "local" and reachable
            else "Connected over LAN"
            if reachable
            else f"HTTP {resp.status_code}"
        )
        return EngineHealth(
            mode=mode,
            reachable=reachable,
            url=base_url,
            latency_ms=elapsed_ms,
            detail=detail,
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        detail = startup_error or f"Unreachable: {type(exc).__name__}"
        return EngineHealth(
            mode=mode,
            reachable=False,
            url=base_url,
            latency_ms=elapsed_ms,
            detail=detail,
        )


async def _probe_engine(
    mode: str,
    base_url: str,
    timeout_sec: float,
    startup_error: Optional[str] = None,
) -> EngineHealth:
    """Check engine status based on integration mode."""
    if mode == "not_integrated":
        return EngineHealth(
            mode="not_integrated",
            reachable=False,
            url=None,
            latency_ms=None,
            detail="Engine not integrated yet",
        )
    if mode == "mock":
        return EngineHealth(
            mode="mock",
            reachable=True,
            url=None,
            latency_ms=0.0,
            detail="Using local deterministic mock adapter",
        )
    return await _probe_http_engine(mode, base_url, timeout_sec, startup_error)


@router.get("/health", response_model=HealthResponse)
async def get_health(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    """Report SQLite persistence health and Life Detection / Structural engine status."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    life_manager = getattr(request.app.state, "life_manager", None)
    life_startup_error = getattr(life_manager, "last_error", None)
    structural_manager = getattr(request.app.state, "structural_manager", None)
    structural_startup_error = getattr(structural_manager, "last_error", None)

    pc2_health = await _probe_engine(
        settings.pc2_mode,
        settings.pc2_base_url,
        settings.engine_timeout_sec,
        startup_error=life_startup_error,
    )
    pc3_health = await _probe_engine(
        settings.pc3_mode,
        settings.pc3_base_url,
        settings.engine_timeout_sec,
        startup_error=structural_startup_error,
    )

    pc2_ok = settings.pc2_mode == "not_integrated" or pc2_health.reachable
    overall_status = "ok" if (db_ok and pc3_health.reachable and pc2_ok) else "degraded"
    return HealthResponse(
        status=overall_status,
        service=settings.app_name,
        version=settings.app_version,
        offline_ready=True,
        database=DatabaseHealth(connected=db_ok, path=str(settings.db_path)),
        engines={
            "life_detection": pc2_health,
            "structural": pc3_health,
        },
    )
