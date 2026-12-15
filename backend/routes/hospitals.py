from fastapi import APIRouter, Depends

from core.db import db
from core.errors import api_error
from core.rbac import require_role
from models import Hospital, Role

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
    requests = await db.verification_requests.find({"hospital_id": own}, {"_id": 0}).sort("created_at", -1).to_list(200)
    incidents = {i["incident_id"]: i async for i in db.incidents.find({"incident_id": {"$in": [r["incident_id"] for r in requests]}})}
    out = []
    for r in requests:
        inc = incidents.get(r["incident_id"], {})
        out.append({
            "request_id": r["request_id"],
            "incident_id": r["incident_id"],
            "hospital_id": own,
            "mandatory": r.get("mandatory", False),
            "status": r.get("status"),
            "arrival_window": r.get("arrival_window"),
            "capability_requirements": inc.get("capability_requirements", []),
            "observation_statuses": {k: v["status"] for k, v in inc.get("observations", {}).items()},
        })
    return {"hospital_id": own, "requests": out}
