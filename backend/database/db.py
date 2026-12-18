"""SQLite engine, session lifecycle, and WAL pragma configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Declarative base for all SQLite ORM models."""


def create_sqlite_engine(db_path: Path) -> Engine:
    """Create a SQLite SQLAlchemy engine configured for local LAN concurrency."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a configured sessionmaker bound to the SQLite engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    """Create all tables if they do not exist."""
    import backend.database.models  # noqa: F401  Ensure ORM models are registered

    Base.metadata.create_all(bind=engine)


def yield_session(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """Dependency helper that yields a DB session and closes it safely."""
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
