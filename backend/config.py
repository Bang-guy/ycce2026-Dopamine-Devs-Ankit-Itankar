"""Configuration settings for the SUB-SURFACE Central Rescue OS backend."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("SUBSURFACE_DATA_DIR", str(BASE_DIR / "data")))
UPLOAD_DIR = Path(os.getenv("SUBSURFACE_UPLOAD_DIR", str(DATA_DIR / "uploads")))
DB_PATH = Path(os.getenv("SUBSURFACE_DB_PATH", str(DATA_DIR / "subsurface.db")))

_PC3_VENV_PYTHON = BASE_DIR / ".venv-pc3" / "Scripts" / "python.exe"
DEFAULT_STRUCTURAL_PYTHON = (
    _PC3_VENV_PYTHON if _PC3_VENV_PYTHON.is_file() else Path(sys.executable)
)


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables with offline-first defaults."""

    app_name: str = "SUB-SURFACE Central Rescue OS"
    app_version: str = "0.1.0"
    host: str = os.getenv("SUBSURFACE_HOST", "0.0.0.0")
    port: int = int(os.getenv("SUBSURFACE_PORT", "8000"))
    db_path: Path = DB_PATH
    upload_dir: Path = UPLOAD_DIR

    # PC 2 Life Detection integration mode: "local" | "remote" | "mock" | "not_integrated"
    pc2_mode: str = os.getenv("PC2_MODE", "local").lower()
    pc2_base_url: str = os.getenv("PC2_BASE_URL", "http://127.0.0.1:8001").rstrip("/")
    pc2_auto_start: bool = os.getenv("PC2_AUTO_START", "true").lower() in ("1", "true", "yes")
    life_python: Path = Path(os.getenv("SUBSURFACE_LIFE_PYTHON", str(sys.executable)))

    # PC 3 Structural Engine mode: "local" | "remote" | "mock"
    pc3_mode: str = os.getenv("PC3_MODE", "local").lower()
    pc3_base_url: str = os.getenv("PC3_BASE_URL", "http://127.0.0.1:8002").rstrip("/")
    pc3_auto_start: bool = os.getenv("PC3_AUTO_START", "true").lower() in ("1", "true", "yes")
    structural_python: Path = Path(
        os.getenv("SUBSURFACE_STRUCTURAL_PYTHON", str(DEFAULT_STRUCTURAL_PYTHON))
    )
    engine_timeout_sec: float = float(os.getenv("ENGINE_TIMEOUT_SEC", "10.0"))

    # Local optional LLM (Ollama)
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

    # LAN CORS origins: allow all local browser origins by default for Wi-Fi LAN devices
    allowed_origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv("SUBSURFACE_CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ]
    )


def get_settings() -> Settings:
    """Return application settings and ensure local storage directories exist."""
    settings = Settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return settings
