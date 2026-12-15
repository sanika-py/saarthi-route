import uuid
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from core.db import db
from core.errors import api_error
from core.realtime import hub
from core.rbac import actor_of, require_role
from models import AckResponseType, AuditEvent, Capability, RequestOrigin, Role, VerificationRequest, now_utc
from routing.stored_adapter import estimate
from services import ack_service
from services.audit_service import audit
from uerp.params import ACK_DEFAULT_VALIDITY_MIN, ACK_MAX_VALIDITY_MIN, REQUEST_RESPONSE_WINDOW_MIN

router = APIRouter(prefix="/api")
EventId = Field(min_length=8, max_length=64)


class ReceptionRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")


class ResponseIn(BaseModel):
    """Server sets confirmed_at, validity window and version; the client only says what it last saw (based_on_version)."""
    model_config = ConfigDict(extra="forbid", use_enum_values=True)
    event_id: str = EventId
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    response_type: AckResponseType
    limitations: list[str] = Field(default_factory=list, max_length=10)
    responder_ref: Optional[str] = Field(default=None, min_length=1, max_length=80,
                                         description="Phone only: desk or role spoken to. Portal responses use the signed-in coordinator.")
    valid_minutes: int = Field(default=ACK_DEFAULT_VALIDITY_MIN, ge=1, le=ACK_MAX_VALIDITY_MIN)
    based_on_version: int = Field(ge=0)

    @field_validator("limitations")
    @classmethod
    def clean(cls, v: list[str]) -> list[str]:
        items = [s.strip() for s in v if s.strip()]
        if any(len(s) > 200 for s in items):
            raise ValueError("Each limitation must be 200 characters or fewer")
        return items

    @model_validator(mode="after")
    def limitations_rule(self):
        if self.response_type == AckResponseType.ACK_LIMITED.value and not self.limitations:
            raise ValueError("Acknowledge with limitations requires at least one limitation")
        if self.response_type == AckResponseType.ACK.value and self.limitations:
            raise ValueError("A plain acknowledgement carries no limitations; use ACK_LIMITED")
        return self


class RevokeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str = EventId
    based_on_version: int = Field(ge=0)
    reason: Optional[str] = Field(default=None, max_length=200)


class RestrictionIn(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)
    event_id: str = EventId
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    scope: str = Field(min_length=1, max_length=300)
    capabilities_affected: list[Capability] = Field(default_factory=list)


def _own_hospital(member: dict, hospital_id: str) -> str:
    own = member.get("hospital_id")
    if not own or own != hospital_id:
        raise api_error(403, "Coordinators may only respond for their own hospital")
    return own


async def _require_incident_and_hospital(incident_id: str, hospital_id: str, active: bool = False) -> tuple[dict, dict]:
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    if active and inc["status"] != "ACTIVE":
        raise api_error(409, "Incident is not active", "INCIDENT_NOT_ACTIVE")
    h = await db.hospitals.find_one({"hospital_id": hospital_id}, {"_id": 0})
    if h is None:
        raise api_error(422, "Unknown hospital_id", details={"hospital_id": hospital_id})
    return inc, h


@router.post("/incidents/{incident_id}/reception-requests", status_code=201)
async def create_reception_request(incident_id: str, body: ReceptionRequestIn, member: dict = Depends(require_role(Role.DISPATCHER))):
    """Manual dispatcher request (rule-based requests arrive with the Step 08 engine). Departure never waits for it (SI-2)."""
    inc, h = await _require_incident_and_hospital(incident_id, body.hospital_id, active=True)
    if not h["participating"]:
        raise api_error(422, "This hospital is not on the portal; record a telephone verification instead", "NOT_PARTICIPATING")
    if await db.verification_requests.find_one({"incident_id": incident_id, "hospital_id": body.hospital_id, "status": {"$in": ack_service.OPEN}}):
        raise api_error(409, "A request to this hospital is already open", "REQUEST_OPEN")
    now = now_utc()
    route = estimate(inc["location"]["lat"], inc["location"]["lng"], h["lat"], h["lng"])
    window = {"eta_min_low": route["eta_min_low"], "eta_min_high": route["eta_min_high"],
              "earliest_at": (now + timedelta(minutes=route["eta_min_low"])).isoformat(),
              "latest_at": (now + timedelta(minutes=route["eta_min_high"])).isoformat(), "label": route["label"]}
    req = VerificationRequest(request_id=f"REQ-{uuid.uuid4().hex[:10]}", incident_id=incident_id, hospital_id=body.hospital_id,
                              origin=RequestOrigin.DISPATCHER, reason="Reception request sent by dispatcher", status="SENT",
                              requested_by=actor_of(member), arrival_window=window,
                              response_due_at=now + timedelta(minutes=REQUEST_RESPONSE_WINDOW_MIN))
    await db.verification_requests.insert_one(req.to_mongo())
    await audit(AuditEvent(actor=actor_of(member), action="RECEPTION_REQUEST_SENT", entity=f"incidents/{incident_id}",
                           after={"request_id": req.request_id, "hospital_id": body.hospital_id}))
    await hub.broadcast("request.created", {"incident_id": incident_id, "hospital_id": body.hospital_id, "request_id": req.request_id},
                        hospital_id=body.hospital_id)
    return req.model_dump(mode="json", exclude={"id"})


@router.post("/acknowledgements")
async def acknowledge(body: ResponseIn, member: dict = Depends(require_role(Role.HOSPITAL_COORDINATOR))):
    own = _own_hospital(member, body.hospital_id)
    await _require_incident_and_hospital(body.incident_id, own, active=True)
    if not await db.verification_requests.find_one({"incident_id": body.incident_id, "hospital_id": own}, {"_id": 1}):
        raise api_error(404, "No reception request exists for this incident at your hospital")
    actor = actor_of(member)
    return await ack_service.record_response(**{**body.model_dump(), "responder_ref": actor}, source="PORTAL", actor=actor)


@router.post("/acknowledgements/{ack_id}/revoke")
async def revoke_acknowledgement(ack_id: str, body: RevokeIn, member: dict = Depends(require_role(Role.HOSPITAL_COORDINATOR))):
    if not member.get("hospital_id"):
        raise api_error(403, "No hospital is assigned to this coordinator account")
    return await ack_service.revoke(ack_id=ack_id, event_id=body.event_id, based_on_version=body.based_on_version, reason=body.reason,
                                    member_hospital=member["hospital_id"], actor=actor_of(member))


@router.post("/phone-verifications")
async def phone_verification(body: ResponseIn, member: dict = Depends(require_role(Role.DISPATCHER))):
    if not body.responder_ref:
        raise api_error(422, "Record the hospital desk or role you spoke to", details={"field": "responder_ref"})
    await _require_incident_and_hospital(body.incident_id, body.hospital_id, active=True)
    return await ack_service.record_response(**body.model_dump(), source="PHONE_RECORDED", actor=actor_of(member),
                                             recorded_by=member["user_id"])


@router.post("/restrictions", status_code=201)
async def report_restriction(body: RestrictionIn, member: dict = Depends(require_role(Role.HOSPITAL_COORDINATOR))):
    own = _own_hospital(member, body.hospital_id)
    return await ack_service.report_restriction(event_id=body.event_id, hospital_id=own, scope=body.scope,
                                                capabilities=body.capabilities_affected, actor=actor_of(member))
