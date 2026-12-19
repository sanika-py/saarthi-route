"""Human-authorised destination decisions, proposals, escalation, and simulated disruptions (Step 09)."""
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from core.rbac import require_role
from models import Role
from services import decision_service

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)
DECIDERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL)


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    to_hospital_id: str = Field(pattern=r"^H-\d{2}$")
    rationale: Optional[str] = Field(default=None, max_length=400)
    proposal_id: Optional[str] = Field(default=None, max_length=40)


class DeclineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rationale: Optional[str] = Field(default=None, max_length=300)


class EscalateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=300)


class DisruptionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hospital_id: Optional[str] = Field(default=None, pattern=r"^H-\d{2}$")
    delay_multiplier: float = Field(default=1.5, ge=1.0, le=5.0)
    delay_minutes: float = Field(default=0.0, ge=0.0, le=120.0)
    reason: str = Field(default="Simulated monsoon traffic disruption", min_length=1, max_length=200)


@router.get("/incidents/{incident_id}/proposals")
async def list_proposals(incident_id: str, member: dict = Depends(require_role(*READERS))):
    """Return Decision Stability state, pending/past proposals, and active disruptions."""
    return await decision_service.evaluate_stability(incident_id, persist_proposal=True)


@router.post("/decisions", status_code=201)
async def create_decision(body: DecisionIn, member: dict = Depends(require_role(*DECIDERS))):
    """The ONLY endpoint that sets an incident's destination (SI-1). Requires DISPATCHER or MEDICAL_CONTROL."""
    return await decision_service.record_decision(
        incident_id=body.incident_id,
        to_hospital_id=body.to_hospital_id,
        member=member,
        rationale=body.rationale,
        proposal_id=body.proposal_id,
    )


@router.post("/incidents/{incident_id}/proposals/{proposal_id}/decline")
async def decline_proposal(incident_id: str, proposal_id: str, body: DeclineIn, member: dict = Depends(require_role(*DECIDERS))):
    return await decision_service.decline_proposal(
        incident_id=incident_id, proposal_id=proposal_id, member=member, rationale=body.rationale
    )


@router.post("/incidents/{incident_id}/escalate", status_code=201)
async def escalate_incident(incident_id: str, body: EscalateIn, member: dict = Depends(require_role(*DECIDERS))):
    return await decision_service.escalate_incident(incident_id=incident_id, member=member, reason=body.reason)


@router.post("/incidents/{incident_id}/disruptions", status_code=201)
async def simulate_disruption(incident_id: str, body: DisruptionIn, member: dict = Depends(require_role(*READERS))):
    return await decision_service.record_disruption(
        incident_id=incident_id,
        hospital_id=body.hospital_id,
        delay_multiplier=body.delay_multiplier,
        delay_minutes=body.delay_minutes,
        reason=body.reason,
        member=member,
    )
