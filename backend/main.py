"""FastAPI application entrypoint for SUB-SURFACE Central Rescue OS."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import Settings, get_settings
from backend.database.db import create_session_factory, create_sqlite_engine, init_db
from backend.routes.health import router as health_router
from backend.routes.missions import router as missions_router


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Construct and configure the SUB-SURFACE FastAPI application."""
    settings = custom_settings or get_settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    engine = create_sqlite_engine(settings.db_path)
    session_factory = create_session_factory(engine)
    init_db(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            yield
        finally:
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

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix="/api")
    app.include_router(missions_router, prefix="/api")
    return app


app = create_app()
