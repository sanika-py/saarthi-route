"""Decision Stability & Human-Authorised Destination Service (Step 09).
SAFETY INVARIANT SI-1: This module is the ONLY place in the entire codebase that writes
`current_destination_id` on an incident document, and ONLY after explicit human authorisation
by DISPATCHER or MEDICAL_CONTROL."""
import uuid
from datetime import timedelta

from core import clock
from core.db import db
from core.errors import api_error
from core.rbac import actor_of
from core.realtime import hub
from models import (
    AuditEvent,
    AuthorisedBy,
    Decision,
    Proposal,
    ProposalStatus,
    RequestOrigin,
    VerificationOutput,
    VerificationRequest,
    VerificationStatus,
)
from routing.adapter import route_with_fallback
from services.audit_service import audit
from services.evidence_service import evaluate_incident, policy_filter
from uerp import stability_engine
from uerp.params import REQUEST_RESPONSE_WINDOW_MIN


async def active_disruptions(incident_id: str) -> list[dict]:
    return await db.disruptions.find({"incident_id": incident_id, "active": True}, {"_id": 0}).sort("created_at", -1).to_list(50)


async def evaluate_stability(incident_id: str, *, persist_proposal: bool = True) -> dict:
    """Compute Decision Stability Engine state for an incident; optionally persist a PENDING proposal.
    NEVER mutates current_destination_id (SI-1)."""
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    hospitals = await db.hospitals.find({}, {"_id": 0}).to_list(100)
    by_id = {h["hospital_id"]: h for h in hospitals}
    permitted = policy_filter(inc, hospitals)
    now = clock.now()
    disruptions = await active_disruptions(incident_id)

    # Evaluate evidence for permitted candidates plus current destination (even if no longer permitted).
    dest_id = inc.get("current_destination_id")
    eval_hospitals = list(permitted)
    if dest_id and dest_id in by_id and all(h["hospital_id"] != dest_id for h in eval_hospitals):
        eval_hospitals.append(by_id[dest_id])
    evidence = await evaluate_incident(inc, eval_hospitals, now) if eval_hospitals else {}

    origin = inc["location"]
    etas: dict[str, float] = {}
    for h in eval_hospitals:
        r = route_with_fallback(origin, {"lat": h["lat"], "lng": h["lng"], "hospital_id": h["hospital_id"]}, disruptions)
        etas[h["hospital_id"]] = float(r["eta_min"])

    last_dec = await db.decisions.find_one({"incident_id": incident_id}, {"_id": 0}, sort=[("created_at", -1)])
    baseline_eta = None
    if last_dec and last_dec.get("to_hospital_id") == dest_id:
        baseline_eta = (last_dec.get("consequences_shown") or {}).get("baseline_eta_min")

    # Detect if capability requirements were patched after the last decision.
    since = last_dec["created_at"] if last_dec else inc["created_at"]
    req_changed = False
    if dest_id and last_dec:
        patch_audit = await db.audit_events.find_one(
            {"entity": f"incidents/{incident_id}", "action": "INCIDENT_UPDATED", "created_at": {"$gt": since}},
            {"_id": 0, "before": 1, "after": 1},
            sort=[("created_at", -1)],
        )
        if patch_audit and (patch_audit.get("before") or {}).get("capability_requirements") != (patch_audit.get("after") or {}).get("capability_requirements"):
            req_changed = True

    escalated = bool(
        await db.audit_events.find_one(
            {"entity": f"incidents/{incident_id}", "action": "MEDICAL_CONTROL_ESCALATED", "created_at": {"$gt": since}}
        )
    )

    stability = stability_engine.evaluate(
        permitted,
        dest_id,
        evidence,
        etas,
        baseline_destination_eta_min=baseline_eta,
        capability_requirements_changed=req_changed,
        escalated_to_medical_control=escalated,
    )

    if persist_proposal and stability["state"] == "REASSESSMENT_PROPOSED" and stability["proposal"]:
        p = stability["proposal"]
        existing = await db.proposals.find_one(
            {
                "incident_id": incident_id,
                "trigger": p["trigger"],
                "candidate_hospital_id": p["candidate_hospital_id"],
                "created_at": {"$gte": since},
                "status": {"$in": [ProposalStatus.PENDING.value, ProposalStatus.DECLINED.value]},
            },
            {"_id": 0},
        )
        if existing is None:
            doc = Proposal(
                proposal_id=f"PROP-{uuid.uuid4().hex[:10]}",
                incident_id=incident_id,
                trigger=p["trigger"],
                candidate_hospital_id=p["candidate_hospital_id"],
                consequences={**p["consequences"], "trigger_summary": p["trigger_summary"], "candidate_hospital_name": p["candidate_hospital_name"]},
                status=ProposalStatus.PENDING,
            )
            await db.proposals.insert_one(doc.to_mongo())
            await audit(
                AuditEvent(
                    actor="SYSTEM:stability-engine",
                    action="PROPOSAL_CREATED",
                    entity=f"incidents/{incident_id}",
                    after={"proposal_id": doc.proposal_id, "trigger": doc.trigger, "candidate_hospital_id": doc.candidate_hospital_id},
                )
            )
            await hub.broadcast(
                "proposal.created",
                {"incident_id": incident_id, "proposal_id": doc.proposal_id, "candidate_hospital_id": doc.candidate_hospital_id},
            )

    proposals = await db.proposals.find({"incident_id": incident_id}, {"_id": 0}).sort("created_at", -1).to_list(50)
    return {"incident_id": incident_id, "stability": stability, "proposals": proposals, "disruptions": disruptions}


async def record_decision(
    *,
    incident_id: str,
    to_hospital_id: str,
    member: dict,
    rationale: str | None = None,
    proposal_id: str | None = None,
) -> dict:
    """Human-authorised destination decision (SI-1). Writes Decision, updates current_destination_id,
    sends a new mandatory pre-alert (R1, SI-8), audits, and pushes over WebSocket."""
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0})
    if inc is None:
        raise api_error(404, "Incident not found")
    if inc["status"] != "ACTIVE":
        raise api_error(409, "Incident is not active", "INCIDENT_NOT_ACTIVE")
    dest_h = await db.hospitals.find_one({"hospital_id": to_hospital_id}, {"_id": 0})
    if dest_h is None:
        raise api_error(422, "Unknown destination hospital_id", details={"to_hospital_id": to_hospital_id})

    proposal = None
    if proposal_id:
        proposal = await db.proposals.find_one({"proposal_id": proposal_id, "incident_id": incident_id}, {"_id": 0})
        if proposal is None:
            raise api_error(404, "Proposal not found for this incident")
        if proposal["status"] != ProposalStatus.PENDING.value:
            raise api_error(409, f"Proposal is already {proposal['status']}", "PROPOSAL_NOT_PENDING")
        to_hospital_id = proposal["candidate_hospital_id"]
        dest_h = await db.hospitals.find_one({"hospital_id": to_hospital_id}, {"_id": 0})

    clean_rationale = (rationale or "").strip()
    if not clean_rationale:
        if proposal:
            clean_rationale = f"Accepted reassessment proposal {proposal['proposal_id']} ({proposal['trigger']})"
        else:
            raise api_error(422, "A rationale or pending proposal_id is required to authorise a destination decision")

    now = clock.now()
    from_id = inc.get("current_destination_id")
    disruptions = await active_disruptions(incident_id)
    to_route = route_with_fallback(
        inc["location"], {"lat": dest_h["lat"], "lng": dest_h["lng"], "hospital_id": to_hospital_id}, disruptions
    )
    consequences = dict(proposal.get("consequences") or {}) if proposal else {}
    consequences.setdefault("pre_alert_resend_needed", True)
    consequences.setdefault("previous_hospital_notice_needed", bool(from_id and from_id != to_hospital_id))
    consequences["baseline_eta_min"] = to_route["eta_min"]
    consequences["route_source"] = to_route["source"]

    decision = Decision(
        decision_id=f"DEC-{uuid.uuid4().hex[:10]}",
        incident_id=incident_id,
        from_hospital_id=from_id,
        to_hospital_id=to_hospital_id,
        authorised_by=AuthorisedBy(user_id=member["user_id"], role=member["role"]),
        rationale=clean_rationale,
        consequences_shown=consequences,
    )
    await db.decisions.insert_one(decision.to_mongo())

    # The ONLY write of current_destination_id in the entire codebase (SI-1).
    await db.incidents.update_one(
        {"incident_id": incident_id},
        {"$set": {"current_destination_id": to_hospital_id}, "$inc": {"version": 1}},
    )

    if proposal:
        await db.proposals.update_one(
            {"proposal_id": proposal["proposal_id"]},
            {"$set": {"status": ProposalStatus.ACCEPTED.value}},
        )
    # Expire any remaining PENDING proposals now that a new decision was authorised.
    await db.proposals.update_many(
        {"incident_id": incident_id, "status": ProposalStatus.PENDING.value},
        {"$set": {"status": ProposalStatus.EXPIRED.value}},
    )

    # Mandatory pre-alert (R1) to the newly authorised destination (SI-8).
    actor = actor_of(member)
    window = {
        "eta_min_low": to_route["eta_min_low"],
        "eta_min_high": to_route["eta_min_high"],
        "earliest_at": (now + timedelta(minutes=to_route["eta_min_low"])).isoformat(),
        "latest_at": (now + timedelta(minutes=to_route["eta_min_high"])).isoformat(),
        "label": to_route["source_label"],
    }
    pre_alert = VerificationRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:10]}",
        incident_id=incident_id,
        hospital_id=to_hospital_id,
        origin=RequestOrigin.ENGINE,
        output=VerificationOutput.MANDATORY_PRE_ALERT,
        rule_id="R1",
        reason=f"Mandatory pre-alert sent to authorised destination {to_hospital_id} following decision {decision.decision_id} (SI-8).",
        mandatory=True,
        status=VerificationStatus.SENT if dest_h.get("participating") else VerificationStatus.PENDING,
        requested_by=actor,
        arrival_window=window,
        response_due_at=now + timedelta(minutes=REQUEST_RESPONSE_WINDOW_MIN),
    )
    await db.verification_requests.insert_one(pre_alert.to_mongo())

    await audit(
        AuditEvent(
            actor=actor,
            action="DESTINATION_DECISION_AUTHORISED",
            entity=f"incidents/{incident_id}",
            before={"current_destination_id": from_id},
            after={
                "decision_id": decision.decision_id,
                "to_hospital_id": to_hospital_id,
                "proposal_id": proposal_id,
                "rationale": clean_rationale,
                "pre_alert_request_id": pre_alert.request_id,
            },
        )
    )
    await hub.broadcast(
        "decision.authorised",
        {
            "incident_id": incident_id,
            "decision_id": decision.decision_id,
            "from_hospital_id": from_id,
            "to_hospital_id": to_hospital_id,
        },
        hospital_id=to_hospital_id,
    )
    return {
        "decision": decision.model_dump(mode="json", exclude={"id"}),
        "pre_alert": pre_alert.model_dump(mode="json", exclude={"id"}),
        "route": to_route,
    }


async def decline_proposal(*, incident_id: str, proposal_id: str, member: dict, rationale: str | None = None) -> dict:
    """Decline a pending proposal and preserve the current destination."""
    prop = await db.proposals.find_one({"proposal_id": proposal_id, "incident_id": incident_id}, {"_id": 0})
    if prop is None:
        raise api_error(404, "Proposal not found for this incident")
    if prop["status"] != ProposalStatus.PENDING.value:
        raise api_error(409, f"Proposal is already {prop['status']}", "PROPOSAL_NOT_PENDING")
    await db.proposals.update_one(
        {"proposal_id": proposal_id},
        {"$set": {"status": ProposalStatus.DECLINED.value}},
    )
    await audit(
        AuditEvent(
            actor=actor_of(member),
            action="PROPOSAL_DECLINED",
            entity=f"incidents/{incident_id}",
            after={"proposal_id": proposal_id, "candidate_hospital_id": prop["candidate_hospital_id"], "rationale": rationale},
        )
    )
    await hub.broadcast("proposal.declined", {"incident_id": incident_id, "proposal_id": proposal_id})
    return {"proposal_id": proposal_id, "status": ProposalStatus.DECLINED.value, "preserved": True}


async def escalate_incident(*, incident_id: str, member: dict, reason: str) -> dict:
    """Escalate an incident to medical control without changing its destination."""
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0, "incident_id": 1})
    if inc is None:
        raise api_error(404, "Incident not found")
    await audit(
        AuditEvent(
            actor=actor_of(member),
            action="MEDICAL_CONTROL_ESCALATED",
            entity=f"incidents/{incident_id}",
            after={"reason": reason.strip()},
        )
    )
    await hub.broadcast("incident.escalated", {"incident_id": incident_id, "reason": reason.strip()})
    return {"incident_id": incident_id, "state": "ESCALATED", "reason": reason.strip()}


async def record_disruption(
    *,
    incident_id: str,
    hospital_id: str | None,
    delay_multiplier: float,
    delay_minutes: float,
    reason: str,
    member: dict,
) -> dict:
    """Record a simulated traffic/flood disruption for an incident.
    Produces a reassessment proposal if ETA worsens beyond ETA_CHANGE_MATERIAL_MIN, NEVER changes destination (SI-1)."""
    inc = await db.incidents.find_one({"incident_id": incident_id}, {"_id": 0, "incident_id": 1})
    if inc is None:
        raise api_error(404, "Incident not found")
    doc = {
        "disruption_id": f"DIS-{uuid.uuid4().hex[:10]}",
        "incident_id": incident_id,
        "hospital_id": hospital_id,
        "delay_multiplier": delay_multiplier,
        "delay_minutes": delay_minutes,
        "reason": reason.strip(),
        "active": True,
        "created_at": clock.now(),
        "version": 1,
    }
    await db.disruptions.insert_one(doc)
    await audit(
        AuditEvent(
            actor=actor_of(member),
            action="DISRUPTION_SIMULATED",
            entity=f"incidents/{incident_id}",
            after={
                "disruption_id": doc["disruption_id"],
                "hospital_id": hospital_id,
                "delay_multiplier": delay_multiplier,
                "delay_minutes": delay_minutes,
                "reason": doc["reason"],
            },
        )
    )
    await hub.broadcast("disruption.simulated", {"incident_id": incident_id, "disruption_id": doc["disruption_id"]})
    eval_out = await evaluate_stability(incident_id, persist_proposal=True)
    return {"disruption": {k: v for k, v in doc.items() if k != "_id"}, **eval_out}
