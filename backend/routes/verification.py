"""Selective Verification Engine routes (Step 08).
Requests are asynchronous and non-blocking (SI-2), never change a destination (SI-1),
and never suppress the mandatory pre-alert (SI-8)."""
import uuid
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query

from core import clock
from core.db import db
from core.errors import api_error
from core.rbac import actor_of, require_role
from core.realtime import hub
from models import AuditEvent, RequestOrigin, Role, VerificationOutput, VerificationRequest, VerificationStatus
from routing.stored_adapter import estimate
from services.ack_service import OPEN, latest_ack, response_version
from services.audit_service import audit
from services.evidence_service import evaluate_incident, policy_filter
from uerp import verification_engine
from uerp.params import (
    ETA_DELTA_MATERIAL_MIN,
    REASSESS_WINDOW_MIN,
    REQUEST_RESPONSE_WINDOW_MIN,
    RESPONSE_LATENCY_EST_MIN,
)

router = APIRouter(prefix="/api")
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)


async def _load_and_evaluate(
    incident_id: str,
    *,
    remaining_window_min: Optional[float] = None,
    expected_latency_min: Optional[float] = None,
) -> tuple[dict, list[dict], dict, dict]:
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    hospitals = await db.hospitals.find({}, {"_id": 0}).to_list(100)
    permitted = policy_filter(inc, hospitals)
    now = clock.now()
    evidence = await evaluate_incident(inc, permitted, now)
    loc = inc["location"]
    routes = {h["hospital_id"]: estimate(loc["lat"], loc["lng"], h["lat"], h["lng"]) for h in permitted}
    etas = {hid: r["eta_min_low"] for hid, r in routes.items()}
    broad = not (inc.get("capability_requirements") or [])
    result = verification_engine.evaluate(
        permitted,
        inc.get("current_destination_id"),
        evidence,
        etas,
        expected_response_latency_min=(
            RESPONSE_LATENCY_EST_MIN if expected_latency_min is None else expected_latency_min
        ),
        remaining_reassessment_window_min=(
            REASSESS_WINDOW_MIN if remaining_window_min is None else remaining_window_min
        ),
        eta_delta_material_min=ETA_DELTA_MATERIAL_MIN,
        broad_set=broad,
    )
    return inc, permitted, routes, result


@router.get("/incidents/{incident_id}/verification")
async def get_verification(
    incident_id: str,
    remaining_window_min: Optional[float] = Query(default=None, ge=0, le=240),
    expected_latency_min: Optional[float] = Query(default=None, ge=0, le=120),
    member: dict = Depends(require_role(*READERS)),
):
    """Return ranked Selective Verification Engine outputs (R0–R6) with reasons, inputs, and workload."""
    inc, permitted, _, result = await _load_and_evaluate(
        incident_id,
        remaining_window_min=remaining_window_min,
        expected_latency_min=expected_latency_min,
    )
    requests = await db.verification_requests.find({"incident_id": incident_id}, {"_id": 0}).sort("created_at", -1).to_list(200)
    versions = {}
    for h in permitted:
        ack = await latest_ack(incident_id, h["hospital_id"])
        versions[h["hospital_id"]] = response_version(ack)
    return {
        "incident_id": incident_id,
        "evaluated_at": clock.now().isoformat(),
        "requirements": sorted(inc.get("capability_requirements") or []),
        **result,
        "response_versions": versions,
        "requests": requests,
    }


@router.post("/incidents/{incident_id}/verification", status_code=201)
async def create_verification_requests(
    incident_id: str,
    remaining_window_min: Optional[float] = Query(default=None, ge=0, le=240),
    expected_latency_min: Optional[float] = Query(default=None, ge=0, le=120),
    member: dict = Depends(require_role(Role.DISPATCHER)),
):
    """Create asynchronous verification_requests (R1 mandatory pre-alert + actionable queue) and audit events.
    Returns immediately without awaiting any hospital response (SI-2)."""
    inc, _, routes, result = await _load_and_evaluate(
        incident_id,
        remaining_window_min=remaining_window_min,
        expected_latency_min=expected_latency_min,
    )
    if inc["status"] != "ACTIVE":
        raise api_error(409, "Incident is not active", "INCIDENT_NOT_ACTIVE")

    now = clock.now()
    actor = actor_of(member)
    created, skipped = [], []

    async def _enqueue(entry: dict, *, mandatory: bool) -> None:
        hid = entry["hospital_id"]
        if mandatory:
            exists = await db.verification_requests.find_one(
                {"incident_id": incident_id, "hospital_id": hid, "mandatory": True}
            )
        else:
            exists = await db.verification_requests.find_one(
                {"incident_id": incident_id, "hospital_id": hid, "mandatory": False, "status": {"$in": OPEN}}
            )
        if exists:
            skipped.append({"hospital_id": hid, "rule_id": entry["rule_id"], "reason": "Already open or sent"})
            return

        r = routes[hid]
        window = {
            "eta_min_low": r["eta_min_low"],
            "eta_min_high": r["eta_min_high"],
            "earliest_at": (now + timedelta(minutes=r["eta_min_low"])).isoformat(),
            "latest_at": (now + timedelta(minutes=r["eta_min_high"])).isoformat(),
            "label": r["label"],
        }
        status = VerificationStatus.SENT if entry.get("participating") else VerificationStatus.PENDING
        req = VerificationRequest(
            request_id=f"REQ-{uuid.uuid4().hex[:10]}",
            incident_id=incident_id,
            hospital_id=hid,
            origin=RequestOrigin.ENGINE,
            output=VerificationOutput(entry["output"]),
            rule_id=entry["rule_id"],
            reason=entry["reason"],
            mandatory=mandatory,
            status=status,
            requested_by=actor,
            arrival_window=window,
            response_due_at=now + timedelta(minutes=REQUEST_RESPONSE_WINDOW_MIN),
        )
        await db.verification_requests.insert_one(req.to_mongo())
        await audit(
            AuditEvent(
                actor=actor,
                action="MANDATORY_PRE_ALERT_SENT" if mandatory else "VERIFICATION_REQUEST_CREATED",
                entity=f"incidents/{incident_id}",
                after={
                    "request_id": req.request_id,
                    "hospital_id": hid,
                    "output": entry["output"],
                    "rule_id": entry["rule_id"],
                    "mandatory": mandatory,
                },
            )
        )
        await hub.broadcast(
            "request.created",
            {"incident_id": incident_id, "hospital_id": hid, "request_id": req.request_id, "mandatory": mandatory},
            hospital_id=hid,
        )
        created.append(req.model_dump(mode="json", exclude={"id"}))

    # R1: Mandatory pre-alert is always created first and never suppressed (SI-8).
    if result["mandatory_pre_alert"]:
        await _enqueue(result["mandatory_pre_alert"], mandatory=True)

    # Actionable non-mandatory queue entries (ESCALATE, VERIFY_FIRST, OPTIONAL_FOLLOW_UP).
    for item in result["queue"]:
        await _enqueue(item, mandatory=False)

    # Audit R0 abstain/escalation if no permissible candidates exist.
    if result["abstain"]:
        await audit(
            AuditEvent(
                actor=actor,
                action="VERIFICATION_ABSTAIN_R0",
                entity=f"incidents/{incident_id}",
                after={"rule_id": "R0", "reason": result["abstain"]["reason"]},
            )
        )

    return {
        "incident_id": incident_id,
        "created": created,
        "skipped": skipped,
        "communication_workload": result["communication_workload"],
        "mandatory_pre_alert": result["mandatory_pre_alert"],
        "abstain": result["abstain"],
    }
