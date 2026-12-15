import asyncio
import json
import logging

from fastapi import WebSocket


class Hub:
    """In-process WebSocket fan-out (single backend worker). Coordinators only receive their own hospital's events."""

    def __init__(self):
        self.connections: dict[WebSocket, dict] = {}

    def add(self, ws: WebSocket, member: dict) -> None:
        self.connections[ws] = member

    def remove(self, ws: WebSocket) -> None:
        self.connections.pop(ws, None)

    async def broadcast(self, kind: str, data: dict, hospital_id: str | None = None) -> None:
        message = json.dumps({"type": kind, "data": data}, default=str)
        for ws, member in list(self.connections.items()):
            if member["role"] == "HOSPITAL_COORDINATOR" and member.get("hospital_id") != hospital_id:
                continue
            try:
                await asyncio.wait_for(ws.send_text(message), timeout=2)
            except Exception as exc:
                logging.getLogger(__name__).info("ws send failed, dropping: %s", exc)
                self.remove(ws)


hub = Hub()
