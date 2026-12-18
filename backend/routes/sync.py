"""WebSocket endpoint for real-time multi-device LAN synchronization."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from backend.services.ws_manager import ws_manager

router = APIRouter(tags=["sync"])


@router.websocket("/sync")
async def websocket_sync(
    websocket: WebSocket,
    mission_id: str = Query(default="*", min_length=1, max_length=64),
    device_id: str = Query(default="anonymous", max_length=64),
) -> None:
    """Maintain live WebSocket channel for LAN desktop and mobile dashboards."""
    await ws_manager.connect(websocket, mission_id)
    try:
        count = await ws_manager.active_count()
        await websocket.send_json(
            {
                "event": "device_presence",
                "mission_id": mission_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "payload": {
                    "device_id": device_id,
                    "connected_clients": count,
                },
            }
        )
        while True:
            msg = await websocket.receive_text()
            if msg.strip().lower() == "ping":
                await websocket.send_json(
                    {
                        "event": "pong",
                        "mission_id": mission_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "payload": {},
                    }
                )
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)
