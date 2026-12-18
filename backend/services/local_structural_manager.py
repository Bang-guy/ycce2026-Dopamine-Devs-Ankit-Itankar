"""Subprocess lifecycle manager for running the Structural Engine locally on PC 1."""

from __future__ import annotations

import asyncio
import subprocess
from typing import Optional
from urllib.parse import urlparse

import httpx

from backend.config import BASE_DIR, Settings


class LocalStructuralManager:
    """Starts and stops engines.structural.api on 127.0.0.1:8002 when PC3_MODE=local."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._process: Optional[subprocess.Popen[bytes]] = None
        self.last_error: Optional[str] = None

    def _port(self) -> int:
        parsed = urlparse(self.settings.pc3_base_url)
        return parsed.port or 8002

    async def _is_healthy(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=1.0) as client:
                resp = await client.get(f"{self.settings.pc3_base_url}/health")
                return resp.status_code == 200
        except Exception:
            return False

    async def ensure_running(self) -> None:
        """Ensure local structural engine is running without crashing PC 1 on failure."""
        if self.settings.pc3_mode != "local" or not self.settings.pc3_auto_start:
            return

        if await self._is_healthy():
            self.last_error = None
            return

        python_exe = self.settings.structural_python
        if not python_exe.is_file():
            self.last_error = f"Structural Python interpreter not found at {python_exe}"
            return

        port = self._port()
        try:
            self._process = subprocess.Popen(
                [
                    str(python_exe),
                    "-m",
                    "uvicorn",
                    "engines.structural.api:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                ],
                cwd=str(BASE_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        except Exception as exc:
            self.last_error = f"Failed to launch local structural engine: {exc}"
            self._process = None
            return

        # Poll /health up to 10 seconds for local OpenSeesPy + FastAPI startup
        for _ in range(40):
            if self._process.poll() is not None:
                stderr_tail = ""
                if self._process.stderr:
                    stderr_tail = self._process.stderr.read().decode("utf-8", errors="replace")[-300:]
                self.last_error = (
                    f"Local structural engine exited ({self._process.returncode}): {stderr_tail.strip()}"
                )
                self._process = None
                return
            if await self._is_healthy():
                self.last_error = None
                return
            await asyncio.sleep(0.25)

        self.last_error = f"Timed out waiting for local structural engine on 127.0.0.1:{port}"

    def stop(self) -> None:
        """Terminate the managed local structural subprocess if PC 1 started it."""
        if self._process is None:
            return
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                self._process.kill()
        self._process = None
