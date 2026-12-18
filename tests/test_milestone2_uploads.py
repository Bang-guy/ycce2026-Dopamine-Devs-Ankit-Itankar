"""Milestone 2 BCK-06 verification tests: safe upload validation, SHA-256, and SQLite metadata."""

from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        db_path=tmp_path / "test_uploads.db",
        upload_dir=tmp_path / "uploads",
        pc3_auto_start=False,
    )
    return TestClient(create_app(settings))


def test_upload_signal_and_rubble_preserves_bytes_and_sha256(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Upload Test", "location": "Sector 3"},
        ).json()["mission_id"]

        csv_bytes = b"t,ch1,ch2\n0.0,0.12,-0.04\n"
        r1 = client.post(
            f"/api/uploads/{mid}",
            data={"artifact_type": "signal"},
            files={"file": ("../../evil/case_01.csv", csv_bytes, "text/csv")},
        )
        assert r1.status_code == 201
        meta1 = r1.json()
        assert meta1["filename"] == "case_01.csv"
        assert meta1["size_bytes"] == len(csv_bytes)
        assert meta1["sha256"] == hashlib.sha256(csv_bytes).hexdigest()
        stored = Path(meta1["stored_path"])
        assert stored.exists()
        assert stored.read_bytes() == csv_bytes
        assert (tmp_path / "uploads") in stored.parents

        obj_bytes = b"v 0 0 0\nv 1 0 0\n"
        r2 = client.post(
            f"/api/uploads/{mid}",
            data={"artifact_type": "rubble"},
            files={"file": ("rubble_01.obj", obj_bytes, "text/plain")},
        )
        assert r2.status_code == 201

        listed = client.get(f"/api/uploads/{mid}")
        assert listed.status_code == 200
        assert listed.json()["count"] == 2


def test_upload_rejects_invalid_extension_and_empty_file(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Validation Test", "location": "Sector 9"},
        ).json()["mission_id"]

        bad_ext = client.post(
            f"/api/uploads/{mid}",
            data={"artifact_type": "signal"},
            files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
        )
        assert bad_ext.status_code == 400
        assert bad_ext.json()["error_code"] == "HTTP_400"

        empty = client.post(
            f"/api/uploads/{mid}",
            data={"artifact_type": "signal"},
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        assert empty.status_code == 400
