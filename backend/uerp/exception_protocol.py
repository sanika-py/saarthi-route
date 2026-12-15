"""Reception Exception Protocol: pure record builders and rules. No database access; callers persist the results."""
from datetime import datetime, timedelta

from uerp.evidence_engine import effective_version

OPEN_REQUEST = ("PENDING", "SENT")


def response_version(ack: dict | None) -> int:
    """Version a new response must be based on: the latest acknowledgement-or-revocation (SI-4)."""
    return effective_version(ack) if ack else 0


def is_current_basis(based_on_version: int, latest: dict | None) -> bool:
    return based_on_version == response_version(latest)


def limitations(response_type: str, items: list[str]) -> list[str]:
    cleaned = [s.strip() for s in items if s.strip()]
    if response_type == "ACK_LIMITED" and not cleaned:
        raise ValueError("Acknowledge with limitations requires at least one limitation")
    if response_type == "ACK" and cleaned:
        raise ValueError("A plain acknowledgement carries no limitations; use ACK_LIMITED")
    return cleaned


def acknowledgement(*, ack_id: str, incident_id: str, hospital_id: str, response_type: str, items: list[str], responder_ref: str,
                    source: str, version: int, now: datetime, valid_minutes: int, request_id: str | None = None,
                    event_id: str | None = None, recorded_by: str | None = None) -> dict:
    """ACK, ACK_LIMITED or UNABLE_TO_CONFIRM. Timestamps and version come from the server, never the client."""
    if source == "PHONE_RECORDED" and not (recorded_by and responder_ref):
        raise ValueError("A phone record needs the recording dispatcher and the hospital desk or role spoken to")
    return {"ack_id": ack_id, "incident_id": incident_id, "hospital_id": hospital_id, "evidence_source": source,
            "response_type": response_type, "responder_ref": responder_ref, "confirmed_at": now, "valid_from": now,
            "valid_until": now + timedelta(minutes=valid_minutes), "limitations": limitations(response_type, items),
            "version": version, "status": "ACTIVE", "revoked_at_version": None, "request_id": request_id,
            "event_id": event_id, "recorded_by": recorded_by}


def unable_to_confirm(**kw) -> dict:
    return acknowledgement(response_type="UNABLE_TO_CONFIRM", **kw)


def phone_record(**kw) -> dict:
    return acknowledgement(source="PHONE_RECORDED", **kw)


def can_revoke(ack: dict) -> bool:
    return ack.get("status") == "ACTIVE"


def revocation(version: int, now: datetime, reason: str | None) -> dict:
    return {"status": "REVOKED", "revoked_at_version": version, "revoked_at": now, "revoke_reason": reason}


def restriction(*, hospital_id: str, scope: str, capabilities: list[str], version: int, now: datetime, reported_by: str,
                event_id: str, affected: list[str]) -> dict:
    if not scope.strip():
        raise ValueError("A restriction needs a scope")
    return {"hospital_id": hospital_id, "scope": scope.strip(), "capabilities_affected": list(capabilities), "reported_at": now,
            "active": True, "version": version, "reported_by": reported_by, "event_id": event_id, "affected_incidents": affected}


def no_response_due(requests: list[dict], now: datetime) -> list[str]:
    """Open requests past their response window. The result records silence only (SI-5)."""
    return [r["request_id"] for r in requests if r.get("status") in OPEN_REQUEST and r.get("response_due_at") and r["response_due_at"] <= now]


def affected_incidents(hospital_id: str, incidents: list[dict], requests: list[dict], acks: list[dict]) -> list[str]:
    linked = {r["incident_id"] for r in requests if r["hospital_id"] == hospital_id}
    linked |= {a["incident_id"] for a in acks if a["hospital_id"] == hospital_id and a.get("status") == "ACTIVE"}
    return sorted(i["incident_id"] for i in incidents
                  if i.get("status") == "ACTIVE" and (i.get("current_destination_id") == hospital_id or i["incident_id"] in linked))
