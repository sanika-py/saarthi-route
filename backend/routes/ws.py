from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

import clerk_auth
from core.db import db
from core.rbac import IN_ENV, effective_role
from core.realtime import hub

router = APIRouter(prefix="/api")


async def member_from_token(token: str) -> dict | None:
    from core.demo_auth import demo_member, is_demo_mode
    if is_demo_mode() and (not token or token.startswith("demo:")):
        parts = token.split(":") if token else ["demo", "DISPATCHER"]
        role = parts[1] if len(parts) > 1 else "DISPATCHER"
        hosp = parts[2] if len(parts) > 2 else None
        return demo_member(role, hosp)
    try:
        claims = await run_in_threadpool(clerk_auth.verify_session_token, token)
    except HTTPException:
        return None
    member = await db.users.find_one({"user_id": claims["sub"], **IN_ENV}, {"_id": 0})
    if not member or effective_role(member.get("role")) == "PENDING":
        return None
    return {**member, "role": effective_role(member.get("role"))}


@router.websocket("/ws")
async def ws_endpoint(websocket: WebSocket, token: str = ""):
    member = await member_from_token(token)
    if member is None:
        await websocket.close(code=4401)
        return
    await websocket.accept()
    hub.add(websocket, member)
    await websocket.send_json({"type": "hello", "data": {"role": member["role"], "hospital_id": member.get("hospital_id")}})
    try:
        while True:
            if await websocket.receive_text() == "ping":
                await websocket.send_json({"type": "pong", "data": {}})
    except WebSocketDisconnect:
        hub.remove(websocket)
