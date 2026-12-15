from fastapi import APIRouter, Depends, Query

from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import AuditEvent, Evidence, Role

router = APIRouter(prefix="/api")


@router.get("/incidents/{incident_id}/evidence")
async def incident_evidence(incident_id: str, member: dict = Depends(require_role(Role.DISPATCHER, Role.MEDICAL_CONTROL))):
    """Stub until Step 07: returns stored evidence records only; no state is computed here."""
    if not await db.incidents.find_one({"incident_id": incident_id}, {"_id": 1}):
        raise api_error(404, "Incident not found")
    docs = await db.evidence.find({"incident_id": incident_id}).sort([("hospital_id", 1), ("version", -1)]).to_list(1000)
    return {"incident_id": incident_id, "computed": False, "evidence": [Evidence.from_mongo(d).model_dump(mode="json") for d in docs]}


@router.get("/audit")
async def audit_trail(limit: int = Query(100, ge=1, le=500), entity: str | None = None,
                      member: dict = Depends(require_role(Role.ADMIN, Role.MEDICAL_CONTROL))):
    query = {"entity": {"$regex": f"^{__import__('re').escape(entity)}"}} if entity else {}
    docs = await db.audit_events.find(query).sort("created_at", -1).limit(limit).to_list(limit)
    return [AuditEvent.from_mongo(d).model_dump(mode="json") for d in docs]


@router.post("/decisions", status_code=501)
async def create_decision(member: dict = Depends(require_role(Role.DISPATCHER, Role.MEDICAL_CONTROL))):
    """The only endpoint that will ever set current_destination_id (SI-1). Implemented in Step 09."""
    raise api_error(501, "Destination decisions are implemented in Step 09")
