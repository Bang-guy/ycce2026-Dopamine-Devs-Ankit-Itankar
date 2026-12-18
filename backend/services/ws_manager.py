"""WebSocket connection manager for live LAN synchronization (/api/sync)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class SyncConnectionManager:
    """Tracks connected LAN browsers and broadcasts mission events."""

    def __init__(self) -> None:
        self._connections: dict[WebSocket, str] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, mission_id: str) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[websocket] = mission_id

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.pop(websocket, None)

    async def active_count(self) -> int:
        async with self._lock:
            return len(self._connections)

    async def broadcast(
        self,
        event: str,
        mission_id: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        message = {
            "event": event,
            "mission_id": mission_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": payload or {},
        }
        async with self._lock:
            targets = [
                ws
                for ws, subscribed_id in self._connections.items()
                if subscribed_id in ("*", mission_id)
            ]

        stale: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)

        if stale:
            async with self._lock:
                for ws in stale:
                    self._connections.pop(ws, None)


ws_manager = SyncConnectionManager()
