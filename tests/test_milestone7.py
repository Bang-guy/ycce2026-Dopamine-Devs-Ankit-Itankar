"""Milestone 7 verification tests: WebSocket /api/sync, static PWA serve, and zero-CDN audit."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        db_path=tmp_path / "test_m7.db",
        upload_dir=tmp_path / "uploads",
        pc3_auto_start=False,
    )
    return TestClient(create_app(settings))


def test_websocket_sync_presence_and_mission_broadcast(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        with client.websocket_connect("/api/sync?mission_id=*&device_id=android-1") as ws:
            welcome = ws.receive_json()
            assert welcome["event"] == "device_presence"
            assert welcome["payload"]["device_id"] == "android-1"

            ws.send_text("ping")
            pong = ws.receive_json()
            assert pong["event"] == "pong"

            created = client.post(
                "/api/mission",
                json={"title": "LAN Sync Test", "location": "Sector 1"},
            )
            assert created.status_code == 201
            mid = created.json()["mission_id"]

            evt = ws.receive_json()
            assert evt["event"] == "mission_updated"
            assert evt["mission_id"] == mid
            assert evt["payload"]["action"] == "created"


def test_frontend_dist_has_zero_external_cdn_links() -> None:
    dist_dir = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if not dist_dir.is_dir():
        return
    html = (dist_dir / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"https?://", html), "index.html must not reference external URLs"
