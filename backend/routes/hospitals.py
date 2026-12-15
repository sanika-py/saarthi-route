from fastapi import APIRouter, Depends

from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import Hospital, Role
from services.ack_service import latest_ack, response_summary, response_version

router = APIRouter(prefix="/api")


@router.get("/hospitals")
async def list_hospitals(member: dict = Depends(require_role(Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN))):
    docs = await db.hospitals.find().sort("hospital_id", 1).to_list(100)
    return [Hospital.from_mongo(d).model_dump(mode="json") for d in docs]


@router.get("/hospital/requests")
async def hospital_requests(member: dict = Depends(require_role(Role.HOSPITAL_COORDINATOR))):
    """Own hospital only, minimum necessary data: temporary ID, arrival window, capability need, observation statuses."""
    own = member.get("hospital_id")
    if not own:
        raise api_error(403, "No hospital is assigned to this coordinator account")
    hospital = await db.hospitals.find_one({"hospital_id": own}, {"_id": 0, "name": 1, "participating": 1})
    requests = await db.verification_requests.find({"hospital_id": own}, {"_id": 0}).sort("created_at", -1).to_list(200)
    incidents = {i["incident_id"]: i async for i in db.incidents.find({"incident_id": {"$in": [r["incident_id"] for r in requests]}})}
    out, seen = [], set()
    for r in requests:
        if r["incident_id"] in seen:  # one card per incident: the latest request
            continue
        seen.add(r["incident_id"])
        inc = incidents.get(r["incident_id"], {})
        ack = await latest_ack(r["incident_id"], own)
        out.append({
            "request_id": r["request_id"],
            "incident_id": r["incident_id"],
            "hospital_id": own,
            "mandatory": r.get("mandatory", False),
            "status": r.get("status"),
            "origin": r.get("origin", "ENGINE"),
            "arrival_window": r.get("arrival_window"),
            "response_due_at": r.get("response_due_at"),
            "capability_requirements": inc.get("capability_requirements", []),
            "observation_statuses": {k: v["status"] for k, v in inc.get("observations", {}).items()},
            "response_version": response_version(ack),
            "latest_response": response_summary(ack),
        })
    restrictions = await db.restrictions.find({"hospital_id": own, "active": True}, {"_id": 0, "reported_by": 0, "event_id": 0}).sort("version", -1).to_list(20)
    return {"hospital_id": own, "hospital_name": (hospital or {}).get("name"), "requests": out, "restrictions": restrictions}
