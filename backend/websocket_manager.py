"""
WebSocket connection manager.
Broadcasts game state updates and advisor advice to all connected frontend clients.
"""
import json
import logging
from typing import Any, Dict, List

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Tracks active WebSocket connections and broadcasts messages to all."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"[WS] Client connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"[WS] Client disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: Dict[str, Any]):
        """Send a JSON message to all connected clients."""
        if not self.active_connections:
            return

        data = json.dumps(message)
        dead = []

        for ws in self.active_connections:
            try:
                await ws.send_text(data)
            except Exception as e:
                logger.warning(f"[WS] Failed to send to client: {e}")
                dead.append(ws)

        for ws in dead:
            self.disconnect(ws)

    async def send_personal(self, websocket: WebSocket, message: Dict[str, Any]):
        """Send a message to one specific client."""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.warning(f"[WS] Failed to send personal message: {e}")
            self.disconnect(websocket)

    @property
    def client_count(self) -> int:
        return len(self.active_connections)


# Singleton instance used across the app
manager = ConnectionManager()
