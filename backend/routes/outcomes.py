"""Outcome reconciliation routes (Step 10). Operational evaluation only; never changes thresholds or destinations."""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from pymongo.errors import DuplicateKeyError

from core import clock
from core.db import db
from core.errors import api_error
from core.rbac import actor_of, require_role
from models import AuditEvent, Outcome, OutcomeSource, Role
from services.audit_service import audit
from services.evidence_service import evaluate_incident, policy_filter
from uerp import reconciliation

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)


class OutcomeIn(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    arrival_at: Optional[datetime] = None
    handover_at: Optional[datetime] = None
    reception_as_expected: Optional[bool] = None
    capability_mismatch: bool = False
    destination_changed: bool = False
    further_transfer: bool = False
    mismatch_reason: Optional[str] = Field(default=None, max_length=400)
    outcome_source: OutcomeSource = OutcomeSource.DISPATCHER_RECORDED


async def _evidence_snapshot_for(inc: dict) -> dict | None:
    dest_id = inc.get("current_destination_id")
    if not dest_id:
        return None
    dest = await db.hospitals.find_one({"hospital_id": dest_id}, {"_id": 0})
    if not dest:
        return None
    ev = await evaluate_incident(inc, [dest], clock.now())
    return ev.get(dest_id)


@router.get("/outcomes")
async def list_outcomes(member: dict = Depends(require_role(*READERS))):
    docs = await db.outcomes.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    out = []
    for d in docs:
        inc = await db.incidents.find_one({"incident_id": d["incident_id"]}, {"_id": 0})
        snap = await _evidence_snapshot_for(inc) if inc else None
        out.append({**d, "reconciliation": reconciliation.reconcile(snap, d)})
    return out


@router.post("/outcomes", status_code=201)
async def record_outcome(body: OutcomeIn, member: dict = Depends(require_role(Role.DISPATCHER))):
    inc = await db.incidents.find_one({"incident_id": body.incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    doc = Outcome(**body.model_dump())
    try:
        await db.outcomes.insert_one(doc.to_mongo())
    except DuplicateKeyError:
        raise api_error(409, "An outcome is already recorded for this incident", "OUTCOME_EXISTS")
    snap = await _evidence_snapshot_for(inc)
    rec = reconciliation.reconcile(snap, doc.model_dump(mode="json", exclude={"id"}))
    await audit(
        AuditEvent(
            actor=actor_of(member),
            action="OUTCOME_RECORDED",
            entity=f"incidents/{body.incident_id}",
            after={"reconciliation_status": rec["reconciliation_status"], "capability_mismatch": doc.capability_mismatch},
        )
    )
    return {**doc.model_dump(mode="json", exclude={"id"}), "reconciliation": rec}
