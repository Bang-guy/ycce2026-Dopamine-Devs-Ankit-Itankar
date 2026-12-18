"""FastAPI dependency providers bound to application state."""

from __future__ import annotations

from typing import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.database.db import yield_session


def get_app_settings(request: Request) -> Settings:
    """Return Settings stored on FastAPI app state."""
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    """Yield a SQLite session from the app's session factory."""
    yield from yield_session(request.app.state.session_factory)
