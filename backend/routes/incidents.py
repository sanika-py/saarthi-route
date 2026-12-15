from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from core.db import db
from core.errors import api_error
from core.realtime import hub
from core.rbac import actor_of, require_role
from models import AuditEvent, Capability, Incident, IncidentLocation, Observation, Priority, Role
from services.audit_service import audit

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: str = Field(min_length=1, max_length=200)
    priority: Priority = Priority.UNKNOWN
    observations: dict[str, Observation] = Field(default_factory=dict)
    capability_requirements: list[Capability] = Field(default_factory=list)
    ambulance_id: str = Field(pattern=r"^AMB-\d{2}$")
    location: IncidentLocation


class IncidentPatch(BaseModel):
    """Destination is deliberately absent: only POST /api/decisions may set it (SI-1)."""
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    scenario: Optional[str] = Field(default=None, min_length=1, max_length=200)
    priority: Optional[Priority] = None
    observations: Optional[dict[str, Observation]] = None
    capability_requirements: Optional[list[Capability]] = None


async def _get(incident_id: str) -> dict:
    doc = await db.incidents.find_one({"incident_id": incident_id})
    if doc is None:
        raise api_error(404, "Incident not found")
    return doc


def _out(doc: dict) -> dict:
    return Incident.from_mongo(doc).model_dump(mode="json")


@router.get("/incidents")
async def list_incidents(status: Optional[str] = "ACTIVE", member: dict = Depends(require_role(*READERS))):
    query = {"status": status} if status else {}
    docs = await db.incidents.find(query).sort("incident_id", 1).to_list(500)
    return [_out(d) for d in docs]


@router.get("/incidents/{incident_id}")
async def get_incident(incident_id: str, member: dict = Depends(require_role(*READERS))):
    return _out(await _get(incident_id))


async def _next_incident_number() -> int:
    """Monotonic counter: an incident ID is never reused, so append-only audit history never mixes incidents."""
    last = await db.incidents.find_one(sort=[("incident_id", -1)], projection={"incident_id": 1})
    floor = int(last["incident_id"].split("-")[1]) if last else 0
    doc = await db.counters.find_one_and_update(
        {"_id": "incident"}, [{"$set": {"seq": {"$add": [{"$max": [{"$ifNull": ["$seq", 0]}, floor]}, 1]}}}],
        upsert=True, return_document=ReturnDocument.AFTER)
    return doc["seq"]


@router.post("/incidents", status_code=201)
async def create_incident(body: IncidentCreate, member: dict = Depends(require_role(Role.DISPATCHER))):
    for _ in range(5):
        n = await _next_incident_number()
        if n > 9999:
            raise api_error(409, "Incident ID space INC-0001..INC-9999 is exhausted")
        incident = Incident(incident_id=f"INC-{n:04d}", patient_ref=f"SYN-PT-{n:04d}", **body.model_dump())
        try:
            await db.incidents.insert_one(incident.to_mongo())
            break
        except DuplicateKeyError:
            continue
    else:
        raise api_error(409, "Could not allocate an incident ID; retry")
    await audit(AuditEvent(actor=actor_of(member), action="INCIDENT_CREATED", entity=f"incidents/{incident.incident_id}",
                           after=incident.model_dump(mode="json", exclude={"id"})))
    out = _out(await _get(incident.incident_id))
    await hub.broadcast("incident.created", {"incident_id": incident.incident_id})
    return out


@router.patch("/incidents/{incident_id}")
async def update_incident(incident_id: str, body: IncidentPatch,
                          member: dict = Depends(require_role(Role.DISPATCHER, Role.MEDICAL_CONTROL))):
    doc = await _get(incident_id)
    if doc["version"] != body.version:
        raise api_error(409, "Incident was changed by someone else; reload and retry", "VERSION_CONFLICT",
                        {"current_version": doc["version"]})
    current = Incident.from_mongo(doc)
    changes = body.model_dump(exclude_unset=True, exclude={"version"})
    if "observations" in changes:
        changes["observations"] = {**current.model_dump()["observations"], **changes["observations"]}
    updated = Incident(**{**current.model_dump(exclude={"id"}), **changes, "version": doc["version"] + 1})
    fields = {k: v for k, v in updated.to_mongo().items() if k in changes or k in ("completeness_pct", "version")}
    res = await db.incidents.update_one({"incident_id": incident_id, "version": body.version}, {"$set": fields})
    if res.matched_count == 0:
        raise api_error(409, "Incident was changed by someone else; reload and retry", "VERSION_CONFLICT")
    before = current.model_dump(mode="json")
    after = updated.model_dump(mode="json")
    await audit(AuditEvent(actor=actor_of(member), action="INCIDENT_UPDATED", entity=f"incidents/{incident_id}",
                           before={k: before.get(k) for k in fields}, after={k: after.get(k) for k in fields}))
    await hub.broadcast("incident.updated", {"incident_id": incident_id, "version": updated.version})
    return _out(await _get(incident_id))
