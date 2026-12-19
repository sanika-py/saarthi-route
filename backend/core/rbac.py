import os

import requests
from fastapi import Depends, HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from starlette.concurrency import run_in_threadpool

from clerk_auth import require_user
from core.db import db
from models import AuditEvent, Role, now_utc
from services.audit_service import audit

ROLES = [r.value for r in Role]
DEFAULT_ROLE = Role.PENDING.value
RETIRED_ROLES: dict[str, str] = {}

ENV = "live" if os.environ.get("CLERK_PUBLISHABLE_KEY", "").startswith("pk_live_") else "preview"
IN_ENV = {"env": {"$in": [ENV, None]}}


def effective_role(role) -> str:
    role = RETIRED_ROLES.get(role, role)
    return role if role in ROLES else DEFAULT_ROLE


def _clerk_identity(user_id: str) -> tuple[str | None, bool]:
    """One Clerk lookup on first sign-in, never per request: (primary email, is verified admin email)."""
    admins = {e.strip().lower() for e in os.environ.get("ADMIN_EMAIL", "").split(",") if e.strip()}
    r = requests.get(f"https://api.clerk.com/v1/users/{user_id}", timeout=10,
                     headers={"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}", "User-Agent": "emergent-app"})
    r.raise_for_status()
    data = r.json()
    emails = data.get("email_addresses", [])
    primary = next((e["email_address"] for e in emails if e["id"] == data.get("primary_email_address_id")), None)
    is_admin = any(e["email_address"].lower() in admins and (e.get("verification") or {}).get("status") == "verified" for e in emails)
    return primary, is_admin


async def current_member(user: dict = Depends(require_user)) -> dict:
    from core.demo_auth import is_demo_mode
    if user.get("is_demo") and is_demo_mode():
        return user
    uid = user["user_id"]
    member = await db.users.find_one({"user_id": uid}, {"_id": 0})
    if member is None or not member.get("role"):
        email, is_admin = await run_in_threadpool(_clerk_identity, uid)
        role = Role.ADMIN.value if is_admin else DEFAULT_ROLE
        await db.users.update_one({"user_id": uid, "role": {"$in": [None, ""]}}, {"$set": {"role": role, "email": email}})
        try:
            member = await db.users.find_one_and_update(
                {"user_id": uid},
                {"$setOnInsert": {"user_id": uid, "role": role, "email": email, "version": 1, "created_at": now_utc()}},
                upsert=True, projection={"_id": 0}, return_document=ReturnDocument.AFTER,
            )
            await audit(AuditEvent(actor=uid, action="USER_FIRST_SIGN_IN", entity=f"users/{uid}", after={"role": role}))
        except DuplicateKeyError:
            member = await db.users.find_one({"user_id": uid}, {"_id": 0})
    if member.get("env") != ENV:
        await db.users.update_one({"user_id": uid}, {"$set": {"env": ENV}})
    return {**member, "env": ENV, "role": effective_role(member.get("role"))}


def require_role(*roles: Role):
    allowed = {r.value for r in roles}

    async def check(member: dict = Depends(current_member)) -> dict:
        if member["role"] not in allowed:
            raise HTTPException(status_code=403, detail="Your role does not permit this action")
        return member
    return check


def actor_of(member: dict) -> str:
    return f"{member['role']}:{member['user_id']}"
