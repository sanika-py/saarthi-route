from fastapi import APIRouter, Depends

from core import clock
from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import Role
from routing.stored_adapter import estimate
from services.ack_service import latest_ack, response_summary
from services.evidence_service import evaluate_incident

router = APIRouter(prefix="/api")
VIEWERS = (Role.AMBULANCE_VIEWER, Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)
UPDATE_TEXT = {
    "ACK": "Hospital acknowledged reception", "ACK_LIMITED": "Hospital acknowledged reception with limitations",
    "UNABLE_TO_CONFIRM": "Hospital unable to confirm reception", "REVOKE": "Hospital revoked its acknowledgement",
    "RESTRICTION": "Hospital reported a service restriction", "NO_RESPONSE": "No response from hospital yet",
    "REPORT": "Hospital report received",
}


async def _destination_block(inc: dict) -> dict:
    dest_id = inc.get("current_destination_id")
    if not dest_id:
        return {"destination": None, "route": None, "reception": None, "restrictions": []}
    h = await db.hospitals.find_one({"hospital_id": dest_id}, {"_id": 0})
    loc = inc["location"]
    restrictions = await db.restrictions.find({"hospital_id": dest_id, "active": True}, {"_id": 0, "scope": 1, "version": 1, "reported_at": 1}).to_list(20)
    ev = (await evaluate_incident(inc, [h], clock.now()))[dest_id]
    summary = response_summary(await latest_ack(inc["incident_id"], dest_id)) or {}
    return {
        "destination": {k: h[k] for k in ("hospital_id", "name", "locality", "participating")},
        "route": estimate(loc["lat"], loc["lng"], h["lat"], h["lng"]),
        "reception": {**summary, "state": ev["display_state"], "label": ev["label"], "note": ev["explanation"],
                      "decision_state": ev["decision_state"], "rule_id": ev["rule_id"]},
        "restrictions": restrictions,
    }


@router.get("/ambulance/{ambulance_id}/status")
async def ambulance_status(ambulance_id: str, member: dict = Depends(require_role(*VIEWERS))):
    """Read-only crew view. Minimum necessary data: no observations, no patient reference."""
    if not ambulance_id.startswith("AMB-") or len(ambulance_id) != 6:
        raise api_error(404, "Unknown ambulance ID")
    out = {"ambulance_id": ambulance_id, "generated_at": clock.now().isoformat(), "incident": None}
    inc = await db.incidents.find_one({"ambulance_id": ambulance_id, "status": "ACTIVE"}, {"_id": 0}, sort=[("created_at", -1)])
    if not inc:
        return out
    events = await db.incident_events.find({"incident_id": inc["incident_id"], "created_at": {"$gte": inc["created_at"]}},
                                           {"_id": 0, "type": 1, "hospital_id": 1, "version": 1, "received_at": 1}).sort("received_at", -1).to_list(10)
    out["incident"] = {"incident_id": inc["incident_id"], "priority": inc["priority"], "locality": inc["location"]["locality"],
                       "capability_requirements": inc.get("capability_requirements", [])}
    out["updates"] = [{**e, "text": UPDATE_TEXT.get(e["type"], e["type"])} for e in events]
    return {**out, **await _destination_block(inc)}
