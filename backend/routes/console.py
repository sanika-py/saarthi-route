from fastapi import APIRouter, Depends

from core import clock
from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import Role
from routing.stored_adapter import estimate
from services.ack_service import response_summary
from services.evidence_service import evaluate_incident, policy_filter

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)
ALERT_TYPES = ["REVOKE", "RESTRICTION", "NO_RESPONSE", "UNABLE_TO_CONFIRM"]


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
    permitted = policy_filter(inc, hospitals)
    evidence = await evaluate_incident(inc, permitted, clock.now())
    loc = inc["location"]
    latest = {}
    async for a in db.acknowledgements.find({"incident_id": incident_id}, {"_id": 0}).sort("version", 1):
        latest[a["hospital_id"]] = a
    open_requests = set(await db.verification_requests.distinct("hospital_id", {"incident_id": incident_id, "status": {"$in": ["PENDING", "SENT"]}}))
    rows = []
    for h in permitted:
        ev = evidence[h["hospital_id"]]
        rows.append({
            "hospital_id": h["hospital_id"], "name": h["name"], "locality": h["locality"], "lat": h["lat"], "lng": h["lng"],
            "declared_capabilities": h["declared_capabilities"], "participating": h["participating"],
            "data_source": h["data_source"], "is_current_destination": h["hospital_id"] == inc.get("current_destination_id"),
            "route": estimate(loc["lat"], loc["lng"], h["lat"], h["lng"]),
            "evidence": {"state": ev["display_state"], "decision_state": ev["decision_state"], "label": ev["label"], "age_min": ev["age_min"],
                         "rule_id": ev["rule_id"], "explanation": ev["explanation"], "arrival_window_covered": ev["arrival_window_covered"], "computed": True},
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
