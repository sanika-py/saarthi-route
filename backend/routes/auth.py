from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from core.db import db
from core.errors import api_error
from core.rbac import ENV, IN_ENV, ROLES, actor_of, current_member, effective_role, require_role
from models import AuditEvent, Role
from services.audit_service import audit

router = APIRouter(prefix="/api")


@router.get("/me")
async def me(member: dict = Depends(current_member)):
    return {k: member.get(k) for k in ("user_id", "email", "role", "hospital_id", "env")}


@router.get("/users")
async def list_users(admin: dict = Depends(require_role(Role.ADMIN))):
    people = await db.users.find(IN_ENV, {"_id": 0}).to_list(1000)
    return {"roles": ROLES, "users": [{**p, "role": effective_role(p.get("role"))} for p in people]}


class RoleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role
    hospital_id: Optional[str] = None


@router.patch("/users/{user_id}/role")
async def set_role(user_id: str, body: RoleIn, admin: dict = Depends(require_role(Role.ADMIN))):
    target = await db.users.find_one({"user_id": user_id, **IN_ENV}, {"_id": 0})
    if target is None:
        raise api_error(404, "User not found")
    hospital_id = body.hospital_id if body.role == Role.HOSPITAL_COORDINATOR else None
    if body.role == Role.HOSPITAL_COORDINATOR:
        if not hospital_id or not await db.hospitals.find_one({"hospital_id": hospital_id}):
            raise api_error(422, "Hospital coordinators need a valid hospital_id")
    if (effective_role(target.get("role")) == Role.ADMIN.value and body.role != Role.ADMIN
            and await db.users.count_documents({"role": Role.ADMIN.value, **IN_ENV}) <= 1):
        raise api_error(409, "Keep at least one administrator")
    after = {"role": body.role.value, "hospital_id": hospital_id, "env": ENV}
    await db.users.update_one({"user_id": user_id}, {"$set": after, "$inc": {"version": 1}})
    await audit(AuditEvent(actor=actor_of(admin), action="ROLE_CHANGED", entity=f"users/{user_id}",
                           before={"role": target.get("role"), "hospital_id": target.get("hospital_id")}, after=after))
    return {"user_id": user_id, **after}
