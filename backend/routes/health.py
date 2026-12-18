"""Health and LAN connectivity inspection endpoint."""

from __future__ import annotations

import time

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.dependencies import get_app_settings, get_db
from backend.schemas.common import DatabaseHealth, EngineHealth, HealthResponse

router = APIRouter(tags=["health"])


async def _probe_remote_engine(mode: str, base_url: str, timeout_sec: float) -> EngineHealth:
    """Check whether an external PC engine is reachable without failing the server."""
    if mode != "remote":
        return EngineHealth(
            mode="mock",
            reachable=True,
            url=None,
            latency_ms=0.0,
            detail="Using local deterministic mock adapter",
        )

    probe_url = f"{base_url}/health"
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=min(timeout_sec, 2.0)) as client:
            resp = await client.get(probe_url)
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        reachable = resp.status_code < 500
        return EngineHealth(
            mode="remote",
            reachable=reachable,
            url=base_url,
            latency_ms=elapsed_ms,
            detail=f"HTTP {resp.status_code}" if not reachable else "Connected over LAN",
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return EngineHealth(
            mode="remote",
            reachable=False,
            url=base_url,
            latency_ms=elapsed_ms,
            detail=f"Unreachable: {type(exc).__name__}",
        )


@router.get("/health", response_model=HealthResponse)
async def get_health(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    """Report SQLite persistence health and PC 2 / PC 3 connectivity."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    pc2_health = await _probe_remote_engine(
        settings.pc2_mode, settings.pc2_base_url, settings.engine_timeout_sec
    )
    pc3_health = await _probe_remote_engine(
        settings.pc3_mode, settings.pc3_base_url, settings.engine_timeout_sec
    )

    overall_status = "ok" if (db_ok and pc2_health.reachable and pc3_health.reachable) else "degraded"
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
