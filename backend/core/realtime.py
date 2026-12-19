import asyncio
import contextlib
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

    async def _current(self, member: dict) -> dict | None:
        from core.demo_auth import is_demo_mode
        if member.get("is_demo") and is_demo_mode():
            return {"role": member["role"], "hospital_id": member.get("hospital_id")}
        # Re-read the role on every push so a demoted or moved user stops receiving events immediately.
        from core.db import db
        from core.rbac import IN_ENV, effective_role
        doc = await db.users.find_one({"user_id": member["user_id"], **IN_ENV}, {"_id": 0, "role": 1, "hospital_id": 1})
        if not doc or effective_role(doc.get("role")) == "PENDING":
            return None
        return {"role": effective_role(doc.get("role")), "hospital_id": doc.get("hospital_id")}

    async def broadcast(self, kind: str, data: dict, hospital_id: str | None = None) -> None:
        message = json.dumps({"type": kind, "data": data}, default=str)
        for ws, member in list(self.connections.items()):
            current = await self._current(member)
            if current is None:
                self.remove(ws)
                with contextlib.suppress(Exception):
                    await ws.close(code=4403)
                continue
            if current["role"] == "HOSPITAL_COORDINATOR" and (not current["hospital_id"] or current["hospital_id"] != hospital_id):
                continue
            try:
                await asyncio.wait_for(ws.send_text(message), timeout=2)
            except Exception as exc:
                logging.getLogger(__name__).info("ws send failed, dropping: %s", exc)
                self.remove(ws)


hub = Hub()
