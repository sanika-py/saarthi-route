from fastapi import APIRouter, Depends

from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import Role
from routing.stored_adapter import estimate
from services.ack_service import response_summary

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)
ALERT_TYPES = ["REVOKE", "RESTRICTION", "NO_RESPONSE", "UNABLE_TO_CONFIRM"]
BROAD_SET = "EMERGENCY_GENERAL"


async def _incident(incident_id: str) -> dict:
    doc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if doc is None:
        raise api_error(404, "Incident not found")
    return doc


@router.get("/incidents/{incident_id}/candidates")
async def candidates(incident_id: str, member: dict = Depends(require_role(*READERS))):
    """Clinical policy filter: declared capabilities must cover the authorised requirements.
    No requirements (condition UNKNOWN) means the broad set: every hospital with general emergency care."""
    inc = await _incident(incident_id)
    required = set(inc.get("capability_requirements") or [])
    hospitals = await db.hospitals.find({}, {"_id": 0}).to_list(100)
    permitted = [h for h in hospitals if (required <= set(h["declared_capabilities"]) if required else BROAD_SET in h["declared_capabilities"])]
    loc = inc["location"]
    latest = {}
    async for a in db.acknowledgements.find({"incident_id": incident_id}, {"_id": 0}).sort("version", 1):
        latest[a["hospital_id"]] = a
    open_requests = set(await db.verification_requests.distinct("hospital_id", {"incident_id": incident_id, "status": {"$in": ["PENDING", "SENT"]}}))
    rows = []
    for h in permitted:
        rows.append({
            "hospital_id": h["hospital_id"], "name": h["name"], "locality": h["locality"], "lat": h["lat"], "lng": h["lng"],
            "declared_capabilities": h["declared_capabilities"], "participating": h["participating"],
            "data_source": h["data_source"], "is_current_destination": h["hospital_id"] == inc.get("current_destination_id"),
            "route": estimate(loc["lat"], loc["lng"], h["lat"], h["lng"]),
            # Step 05 stub: no evidence is evaluated until the Evidence Engine (Step 07).
            "evidence": {"state": "UNKNOWN", "age_min": None, "rule_id": None, "computed": False},
            "latest_response": response_summary(latest.get(h["hospital_id"])),
            "open_request": h["hospital_id"] in open_requests,
        })
    rows.sort(key=lambda r: r["route"]["eta_min_low"])
    abstain = None if rows else {"output": "ABSTAIN", "rule_id": "R0",
                                 "reason": "No hospital in the registry declares every required capability. Escalate to medical control."}
    return {"incident_id": incident_id, "requirements": sorted(required), "broad_set": not required, "candidates": rows, "abstain": abstain}


@router.get("/incidents/{incident_id}/timeline")
async def timeline(incident_id: str, member: dict = Depends(require_role(*READERS))):
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0, "created_at": 1})
    if inc is None:
        raise api_error(404, "Incident not found")
    since = {"created_at": {"$gte": inc["created_at"]}}
    events = await db.incident_events.find({"incident_id": incident_id, **since}, {"_id": 0, "payload": 0}).sort("received_at", -1).to_list(200)
    requests = await db.verification_requests.find({"incident_id": incident_id}, {"_id": 0}).sort("created_at", -1).to_list(200)
    decisions = await db.decisions.find({"incident_id": incident_id}, {"_id": 0}).sort("created_at", -1).to_list(200)
    audit = await db.audit_events.find({"entity": f"incidents/{incident_id}", **since}, {"_id": 0, "before": 0, "after": 0}).sort("created_at", -1).to_list(100)
    return {"incident_id": incident_id, "events": events, "verification_requests": requests, "decisions": decisions, "changes": audit}


@router.get("/console/summary")
async def console_summary(member: dict = Depends(require_role(*READERS))):
    active = await db.incidents.count_documents({"status": "ACTIVE"})
    open_requests = await db.verification_requests.count_documents({"status": {"$in": ["PENDING", "SENT"]}})
    alerts = await db.incident_events.find({"type": {"$in": ALERT_TYPES}}, {"_id": 0, "payload": 0}).sort("received_at", -1).to_list(20)
    return {"active_incidents": active, "open_verification_requests": open_requests, "alerts": alerts}
