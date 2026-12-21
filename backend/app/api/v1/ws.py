"""WebSocket endpoint for real-time SOC dashboard updates."""

from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import get_settings
from app.websocket import manager

logger = logging.getLogger("app.api.ws")

router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """Subscribe to real-time pipeline events.

    Connect with:  ws://<host>/api/v1/ws
    Messages arrive as JSON: {"channel": "events", "type": "...", ...}.
    The client may send `{"type": "ping"}` to keep the connection alive.
    """
    settings = get_settings()
    channel = websocket.query_params.get("channel", "events")
    await manager.connect(websocket, channel)
    try:
        await websocket.send_json(
            {
                "type": "connected",
                "channel": channel,
                "service": settings.project_name,
                "version": settings.version,
            }
        )
        while True:
            # Keep the loop reading so we notice disconnects promptly.
            message = await websocket.receive_text()
            if message.strip() == '{"type": "ping"}':
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket, channel)
