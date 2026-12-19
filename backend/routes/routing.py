"""Routing endpoint for an incident's current authorised destination (Step 09)."""
from fastapi import APIRouter, Depends

from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import Role
from routing.adapter import route_with_fallback
from services.decision_service import active_disruptions

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.AMBULANCE_VIEWER, Role.ADMIN)


@router.get("/routing/{incident_id}")
async def get_routing(incident_id: str, member: dict = Depends(require_role(*READERS))):
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    disruptions = await active_disruptions(incident_id)
    dest_id = inc.get("current_destination_id")
    if not dest_id:
        return {
            "incident_id": incident_id,
            "destination": None,
            "route": None,
            "stops": [{"label": inc["location"]["locality"], "lat": inc["location"]["lat"], "lng": inc["location"]["lng"]}],
            "disruptions": disruptions,
        }
    dest = await db.hospitals.find_one({"hospital_id": dest_id}, {"_id": 0})
    if dest is None:
        raise api_error(404, "Destination hospital not found")
    route = route_with_fallback(
        inc["location"],
        {"lat": dest["lat"], "lng": dest["lng"], "hospital_id": dest["hospital_id"]},
        disruptions,
    )
    return {
        "incident_id": incident_id,
        "destination": {"hospital_id": dest["hospital_id"], "name": dest["name"], "locality": dest["locality"]},
        "route": route,
        "stops": [
            {"label": f"Incident · {inc['location']['locality']}", "lat": inc["location"]["lat"], "lng": inc["location"]["lng"]},
            {"label": f"{dest['name']} ({dest['hospital_id']})", "lat": dest["lat"], "lng": dest["lng"]},
        ],
        "disruptions": disruptions,
    }
