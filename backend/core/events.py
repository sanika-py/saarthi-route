from datetime import datetime
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from pymongo.errors import DuplicateKeyError

from core.db import db
from core.errors import api_error
from core.realtime import hub
from core.rbac import actor_of, require_role
from models import AuditEvent, ProcessedEvent, Role, now_utc
from services.audit_service import audit

router = APIRouter(prefix="/api")


class EventType(str, Enum):
    ACK = "ACK"
    ACK_LIMITED = "ACK_LIMITED"
    UNABLE_TO_CONFIRM = "UNABLE_TO_CONFIRM"
    REVOKE = "REVOKE"
    RESTRICTION = "RESTRICTION"
    REPORT = "REPORT"
    NO_RESPONSE = "NO_RESPONSE"
    PHONE_RECORDED = "PHONE_RECORDED"


class EventSource(str, Enum):
    PORTAL = "PORTAL"
    PHONE_RECORDED = "PHONE_RECORDED"
    SYNTHETIC_FEED = "SYNTHETIC_FEED"


class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)
    event_id: str = Field(min_length=8, max_length=64)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    version: int = Field(ge=1)
    type: EventType
    source: EventSource
    payload: dict[str, Any] = Field(default_factory=dict)
    reported_at: datetime


async def _check_scope(body: EventIn, member: dict) -> None:
    if member["role"] == Role.HOSPITAL_COORDINATOR.value:
        if not member.get("hospital_id") or member.get("hospital_id") != body.hospital_id:
            raise api_error(403, "Coordinators may only send events for their own hospital")
        if body.source != EventSource.PORTAL.value:
            raise api_error(403, "Coordinator events must come from the portal")
    if not await db.incidents.find_one({"incident_id": body.incident_id}, {"_id": 1}):
        raise api_error(422, "Unknown incident_id", details={"incident_id": body.incident_id})
    if not await db.hospitals.find_one({"hospital_id": body.hospital_id}, {"_id": 1}):
        raise api_error(422, "Unknown hospital_id", details={"hospital_id": body.hospital_id})


@router.post("/events")
async def ingest_event(body: EventIn,
                       member: dict = Depends(require_role(Role.DISPATCHER, Role.HOSPITAL_COORDINATOR, Role.ADMIN))):
    """Idempotent (event_id) and version-gated per (incident, hospital). Evidence only: never touches a destination."""
    await _check_scope(body, member)
    seen = await db.processed_events.find_one({"event_id": body.event_id})
    if seen:
        if (seen.get("incident_id"), seen.get("hospital_id")) != (body.incident_id, body.hospital_id):
            raise api_error(409, "event_id was already used for a different incident or hospital", "EVENT_ID_REUSED")
        return {"duplicate": True, "event_id": body.event_id, "original_outcome": seen.get("outcome")}
    key = {"incident_id": body.incident_id, "hospital_id": body.hospital_id}
    latest = await db.incident_events.find_one(key, sort=[("version", -1)], projection={"version": 1})
    latest_version = latest["version"] if latest else 0
    actor = actor_of(member)
    if body.version <= latest_version:
        return await _reject_stale(body, actor, latest_version)
    try:
        await db.processed_events.insert_one(ProcessedEvent(event_id=body.event_id, incident_id=body.incident_id, hospital_id=body.hospital_id).to_mongo())
    except DuplicateKeyError:
        return {"duplicate": True, "event_id": body.event_id, "original_outcome": "ACCEPTED"}
    record = {**body.model_dump(), "actor": actor, "received_at": now_utc(), "created_at": now_utc()}
    try:
        await db.incident_events.insert_one(record)
    except DuplicateKeyError:
        await db.processed_events.update_one({"event_id": body.event_id}, {"$set": {"outcome": "STALE"}})
        return await _reject_stale(body, actor, body.version, record_processed=False)
    await audit(AuditEvent(actor=actor, action=f"EVENT_ACCEPTED_{body.type}", entity=f"events/{body.incident_id}/{body.hospital_id}",
                           after={"event_id": body.event_id, "version": body.version, "type": body.type, "source": body.source}))
    await hub.broadcast("event.accepted", {k: body.model_dump(mode="json")[k] for k in ("event_id", "incident_id", "hospital_id", "version", "type")},
                        hospital_id=body.hospital_id)
    return {"duplicate": False, "accepted": True, "event_id": body.event_id, "version": body.version}


async def _reject_stale(body: EventIn, actor: str, latest_version: int, record_processed: bool = True):
    if record_processed:
        try:
            await db.processed_events.insert_one(ProcessedEvent(event_id=body.event_id, incident_id=body.incident_id,
                                                                hospital_id=body.hospital_id, outcome="STALE").to_mongo())
        except DuplicateKeyError:
            pass
    await audit(AuditEvent(actor=actor, action="EVENT_REJECTED_STALE", entity=f"events/{body.incident_id}/{body.hospital_id}",
                           after={"event_id": body.event_id, "version": body.version, "latest_version": latest_version}))
    raise api_error(409, "Event version is not newer than the latest recorded version", "STALE",
                    {"event_version": body.version, "latest_version": latest_version})
