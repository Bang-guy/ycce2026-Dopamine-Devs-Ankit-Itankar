"""FastAPI application entrypoint for SUB-SURFACE Central Rescue OS."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import BASE_DIR, Settings, get_settings
from backend.database.db import create_session_factory, create_sqlite_engine, init_db
from backend.routes.assistant import router as assistant_router
from backend.routes.dashboard_data import router as dashboard_data_router
from backend.routes.detection import router as detection_router
from backend.routes.health import router as health_router
from backend.routes.missions import router as missions_router
from backend.routes.outcomes import router as outcomes_router
from backend.routes.routing import router as routing_router
from backend.routes.structural import router as structural_router
from backend.routes.sync import router as sync_router
from backend.routes.triage import router as triage_router
from backend.routes.uploads import router as uploads_router
from backend.services.local_engine_manager import ManagedLocalEngine


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Construct and configure the SUB-SURFACE FastAPI application."""
    settings = custom_settings or get_settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    engine = create_sqlite_engine(settings.db_path)
    session_factory = create_session_factory(engine)
    init_db(engine)
    life_manager = ManagedLocalEngine(
        name="Life Detection",
        mode=settings.pc2_mode,
        auto_start=settings.pc2_auto_start,
        base_url=settings.pc2_base_url,
        default_port=8001,
        python_exe=settings.life_python,
        app_module="service:app",
        work_dir=Path(BASE_DIR) / "life ditection",
    )
    structural_manager = ManagedLocalEngine(
        name="Structural Intelligence",
        mode=settings.pc3_mode,
        auto_start=settings.pc3_auto_start,
        base_url=settings.pc3_base_url,
        default_port=8002,
        python_exe=settings.structural_python,
        app_module="engines.structural.api:app",
        work_dir=Path(BASE_DIR),
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await life_manager.ensure_running()
        await structural_manager.ensure_running()
        try:
            yield
        finally:
            life_manager.stop()
            structural_manager.stop()
            engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Offline-first Central Rescue OS for disaster search, structural stability, and coordination.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.life_manager = life_manager
    app.state.structural_manager = structural_manager

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def _http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": f"HTTP_{exc.status_code}",
                "detail": exc.detail,
                "source": "pc1",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error_code": "VALIDATION_ERROR",
                "detail": exc.errors(),
                "source": "pc1",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    app.include_router(health_router, prefix="/api")
    app.include_router(missions_router, prefix="/api")
    app.include_router(routing_router, prefix="/api")
    app.include_router(assistant_router, prefix="/api")
    app.include_router(dashboard_data_router, prefix="/api")
    app.include_router(detection_router, prefix="/api")
    app.include_router(outcomes_router, prefix="/api")
    app.include_router(structural_router, prefix="/api")
    app.include_router(sync_router, prefix="/api")
    app.include_router(triage_router, prefix="/api")
    app.include_router(uploads_router, prefix="/api")

    # Serve built PWA frontend from PC 1 (:8000) when available for single-port offline LAN access
    frontend_dist = Path(BASE_DIR) / "frontend" / "dist"
    if frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend-pwa")

    return app


app = create_app()
