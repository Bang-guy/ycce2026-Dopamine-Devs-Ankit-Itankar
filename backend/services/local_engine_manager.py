"""Parameterized subprocess lifecycle manager for local PC 1 engineering engines."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx


class ManagedLocalEngine:
    """Starts and stops a local Uvicorn FastAPI engine subprocess on 127.0.0.1."""

    def __init__(
        self,
        *,
        name: str,
        mode: str,
        auto_start: bool,
        base_url: str,
        default_port: int,
        python_exe: Path,
        app_module: str,
        work_dir: Path,
    ) -> None:
        self.name = name
        self.mode = mode
        self.auto_start = auto_start
        self.base_url = base_url.rstrip("/")
        self.default_port = default_port
        self.python_exe = python_exe
        self.app_module = app_module
        self.work_dir = work_dir
        self._process: Optional[subprocess.Popen[bytes]] = None
        self.last_error: Optional[str] = None

    def _port(self) -> int:
        parsed = urlparse(self.base_url)
        return parsed.port or self.default_port

    async def _is_healthy(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=1.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except Exception:
            return False

    async def ensure_running(self) -> None:
        """Start the local engine subprocess if mode=='local' and not already healthy."""
        if self.mode != "local" or not self.auto_start:
            return

        if await self._is_healthy():
            self.last_error = None
            return

        if not self.python_exe.is_file():
            self.last_error = f"{self.name} Python interpreter not found at {self.python_exe}"
            return
        if not self.work_dir.is_dir():
            self.last_error = f"{self.name} directory not found at {self.work_dir}"
            return

        port = self._port()
        try:
            self._process = subprocess.Popen(
                [
                    str(self.python_exe),
                    "-m",
                    "uvicorn",
                    self.app_module,
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                ],
                cwd=str(self.work_dir),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        except Exception as exc:
            self.last_error = f"Failed to launch {self.name}: {exc}"
            self._process = None
            return

        for _ in range(40):
            if self._process.poll() is not None:
                stderr_tail = ""
                if self._process.stderr:
                    stderr_tail = self._process.stderr.read().decode("utf-8", errors="replace")[-300:]
                self.last_error = (
                    f"{self.name} exited ({self._process.returncode}): {stderr_tail.strip()}"
                )
                self._process = None
                return
            if await self._is_healthy():
                self.last_error = None
                return
            await asyncio.sleep(0.25)

        self.last_error = f"Timed out waiting for {self.name} on 127.0.0.1:{port}"

    def stop(self) -> None:
        """Terminate the managed subprocess if PC 1 started it."""
        if self._process is None:
            return
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                self._process.kill()
        self._process = None
