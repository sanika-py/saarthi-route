from fastapi import APIRouter, Depends, Query

from core import clock
from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import AuditEvent, Evidence, Role
from services.evidence_service import evaluate_incident, policy_filter

router = APIRouter(prefix="/api")


@router.get("/incidents/{incident_id}/evidence")
async def incident_evidence(incident_id: str, member: dict = Depends(require_role(Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN))):
    """Evidence Engine output for every permitted hospital, computed at read time (expiry is never stored or trusted)."""
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    now = clock.now()
    permitted = policy_filter(inc, await db.hospitals.find({}, {"_id": 0}).sort("hospital_id", 1).to_list(100))
    results = await evaluate_incident(inc, permitted, now)
    docs = await db.evidence.find({"incident_id": incident_id}).sort([("hospital_id", 1), ("version", -1)]).to_list(1000)
    hospitals = [{"name": h["name"], "locality": h["locality"], "participating": h["participating"], **results[h["hospital_id"]]} for h in permitted]
    return {"incident_id": incident_id, "computed": True, "evaluated_at": now, "requirements": sorted(inc.get("capability_requirements") or []),
            "current_destination_id": inc.get("current_destination_id"), "hospitals": hospitals,
            "stored_evidence": [Evidence.from_mongo(d).model_dump(mode="json") for d in docs]}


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
