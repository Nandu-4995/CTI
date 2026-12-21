"""WebSocket connection manager for real-time dashboard updates.

Channels let the pipeline broadcast typed events (e.g. "alerts", "events",
"cloud") without knowing who is connected. Phase 7+ publishes via
`manager.broadcast(...)`; the React client subscribes over /api/v1/ws.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger("app.websocket")


class ConnectionManager:
    """Tracks connected clients per channel and broadcasts JSON messages."""

    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, channel: str = "events") -> None:
        await websocket.accept()
        async with self._lock:
            self._channels[channel].add(websocket)
        logger.info("WS client connected to channel=%s", channel)

    async def disconnect(self, websocket: WebSocket, channel: str = "events") -> None:
        async with self._lock:
            self._channels[channel].discard(websocket)
        logger.info("WS client disconnected from channel=%s", channel)

    async def broadcast(self, channel: str, message: dict[str, Any]) -> int:
        """Send a message to every client on a channel. Returns delivery count.

        Failed sends drop the dead connection instead of raising — one broken
        client must never break the detection pipeline.
        """
        payload = {
            **message,
            "channel": channel,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        async with self._lock:
            targets = list(self._channels.get(channel, set()))
        delivered = 0
        for ws in targets:
            try:
                await ws.send_json(payload)
                delivered += 1
            except Exception:  # noqa: BLE001 — dead socket
                self._channels[channel].discard(ws)
        return delivered

    def channel_count(self, channel: str) -> int:
        return len(self._channels.get(channel, set()))

    @property
    def total_connections(self) -> int:
        return sum(len(v) for v in self._channels.values())


# Process-wide singleton used by the API and (later) the pipeline.
manager = ConnectionManager()
