"""Reception acknowledgements, revocations, restrictions and NO_RESPONSE.
Records evidence only: nothing here reads or changes a destination (SI-1) and silence is never acceptance (SI-5)."""
import asyncio
import uuid
from collections import defaultdict
from contextlib import suppress
from datetime import datetime

_PAIR_LOCKS: dict[tuple[str, str], asyncio.Lock] = defaultdict(asyncio.Lock)

from pymongo.errors import DuplicateKeyError

from core import clock
from core.db import db
from core.errors import api_error
from core.realtime import hub
from models import Acknowledgement, AuditEvent, ProcessedEvent, Restriction, now_utc
from services.audit_service import audit
from uerp import exception_protocol as protocol
from uerp.evidence_engine import ack_state

OPEN = list(protocol.OPEN_REQUEST)
EVENT_TYPE = {"ACK": "ACK", "ACK_LIMITED": "ACK_LIMITED", "UNABLE_TO_CONFIRM": "UNABLE_TO_CONFIRM"}


def new_event_id() -> str:
    return f"sys-{uuid.uuid4().hex}"


async def latest_ack(incident_id: str, hospital_id: str) -> dict | None:
    return await db.acknowledgements.find_one({"incident_id": incident_id, "hospital_id": hospital_id}, {"_id": 0}, sort=[("version", -1)])


def response_version(ack: dict | None) -> int:
    return protocol.response_version(ack)


def reception_state(ack: dict | None, now: datetime | None = None) -> dict:
    """The hospital's own view of its latest response, computed at read time (SI-3)."""
    return ack_state(ack, now or clock.now())


def response_summary(ack: dict | None) -> dict | None:
    if not ack:
        return None
    keep = ("ack_id", "response_type", "status", "version", "revoked_at_version", "limitations", "evidence_source",
            "confirmed_at", "valid_from", "valid_until", "revoked_at")
    return {**{k: ack.get(k) for k in keep}, **reception_state(ack)}


async def replay(event_id: str, incident_id: str | None, hospital_id: str) -> dict | None:
    seen = await db.processed_events.find_one({"event_id": event_id})
    if not seen:
        return None
    if (seen.get("incident_id"), seen.get("hospital_id")) != (incident_id, hospital_id):
        raise api_error(409, "event_id was already used for a different incident or hospital", "EVENT_ID_REUSED")
    return {"duplicate": True, "event_id": event_id, "original_outcome": seen.get("outcome"), "ref": seen.get("ref")}


async def _reject_stale(event_id: str, incident_id: str, hospital_id: str, actor: str, based_on: int, latest: int, claimed: bool):
    if claimed:
        await db.processed_events.update_one({"event_id": event_id}, {"$set": {"outcome": "STALE"}})
    else:
        with suppress(DuplicateKeyError):
            await db.processed_events.insert_one(ProcessedEvent(event_id=event_id, incident_id=incident_id, hospital_id=hospital_id, outcome="STALE").to_mongo())
    await audit(AuditEvent(actor=actor, action="EVENT_REJECTED_STALE", entity=f"events/{incident_id}/{hospital_id}",
                           after={"event_id": event_id, "based_on_version": based_on, "latest_version": latest}))
    raise api_error(409, "A newer response exists for this incident and hospital; reload before responding", "STALE",
                    {"based_on_version": based_on, "latest_version": latest})


async def _latest_event_version(incident_id: str, hospital_id: str) -> int:
    doc = await db.incident_events.find_one({"incident_id": incident_id, "hospital_id": hospital_id}, sort=[("version", -1)], projection={"version": 1})
    return doc["version"] if doc else 0


def _event(event_id, incident_id, hospital_id, version, type_, source, actor, payload) -> dict:
    now = now_utc()
    return {"event_id": event_id, "incident_id": incident_id, "hospital_id": hospital_id, "version": version, "type": type_,
            "source": source, "payload": payload, "reported_at": now, "actor": actor, "received_at": now, "created_at": now}


async def append_system_event(incident_id: str, hospital_id: str, type_: str, actor: str, payload: dict) -> int:
    for _ in range(10):
        v = await _latest_event_version(incident_id, hospital_id) + 1
        try:
            await db.incident_events.insert_one(_event(new_event_id(), incident_id, hospital_id, v, type_, "SYSTEM", actor, payload))
            return v
        except DuplicateKeyError:
            continue
    raise api_error(409, "Could not record the event; retry")


async def _claim(event_id, incident_id, hospital_id, actor, based_on, ref) -> int:
    """Gate on the latest response version, claim the event_id and the next per-(incident, hospital) version."""
    ack = await latest_ack(incident_id, hospital_id)
    latest = response_version(ack)
    if not protocol.is_current_basis(based_on, ack):
        await _reject_stale(event_id, incident_id, hospital_id, actor, based_on, latest, claimed=False)
    try:
        await db.processed_events.insert_one(ProcessedEvent(event_id=event_id, incident_id=incident_id, hospital_id=hospital_id, ref=ref).to_mongo())
    except DuplicateKeyError:
        return -1
    return await _latest_event_version(incident_id, hospital_id) + 1


async def record_response(*, event_id: str, incident_id: str, hospital_id: str, response_type: str, limitations: list[str],
                          responder_ref: str, valid_minutes: int, based_on_version: int, source: str, actor: str,
                          recorded_by: str | None = None) -> dict:
    async with _PAIR_LOCKS[(incident_id, hospital_id)]:
        return await _record_response_locked(
            event_id=event_id, incident_id=incident_id, hospital_id=hospital_id, response_type=response_type,
            limitations=limitations, responder_ref=responder_ref, valid_minutes=valid_minutes,
            based_on_version=based_on_version, source=source, actor=actor, recorded_by=recorded_by,
        )


async def _record_response_locked(*, event_id: str, incident_id: str, hospital_id: str, response_type: str, limitations: list[str],
                                  responder_ref: str, valid_minutes: int, based_on_version: int, source: str, actor: str,
                                  recorded_by: str | None = None) -> dict:
    if (dup := await replay(event_id, incident_id, hospital_id)):
        return dup
    ack_id = f"ACK-{uuid.uuid4().hex[:10]}"
    version = await _claim(event_id, incident_id, hospital_id, actor, based_on_version, ack_id)
    if version < 0:
        return await replay(event_id, incident_id, hospital_id)
    now = now_utc()
    request = await db.verification_requests.find_one({"incident_id": incident_id, "hospital_id": hospital_id}, sort=[("created_at", -1)])
    ack = Acknowledgement(**protocol.acknowledgement(
        ack_id=ack_id, incident_id=incident_id, hospital_id=hospital_id, response_type=response_type, items=limitations,
        responder_ref=responder_ref, source=source, version=version, now=now, valid_minutes=valid_minutes,
        request_id=request["request_id"] if request else None, event_id=event_id, recorded_by=recorded_by))
    limitations = ack.limitations
    payload = {"ack_id": ack_id, "limitations": limitations}
    try:
        await db.incident_events.insert_one(_event(event_id, incident_id, hospital_id, version, EVENT_TYPE[response_type], source, actor, payload))
    except DuplicateKeyError:
        await _reject_stale(event_id, incident_id, hospital_id, actor, based_on_version, version, claimed=True)
    await db.acknowledgements.update_many({"incident_id": incident_id, "hospital_id": hospital_id, "status": "ACTIVE"}, {"$set": {"status": "SUPERSEDED"}})
    await db.acknowledgements.insert_one(ack.to_mongo())
    await db.verification_requests.update_many({"incident_id": incident_id, "hospital_id": hospital_id, "status": {"$in": OPEN + ["NO_RESPONSE"]}},
                                               {"$set": {"status": "RESPONDED", "responded_at": now}})
    await audit(AuditEvent(actor=actor, action=f"RESPONSE_RECORDED_{response_type}", entity=f"incidents/{incident_id}",
                           after={"ack_id": ack_id, "hospital_id": hospital_id, "version": version, "source": source, "limitations": limitations}))
    await hub.broadcast("ack.recorded", {"incident_id": incident_id, "hospital_id": hospital_id, "version": version, "type": response_type}, hospital_id=hospital_id)
    return {"duplicate": False, "accepted": True, "event_id": event_id, "acknowledgement": response_summary(ack.model_dump(exclude={"id"}))}


async def revoke(*, ack_id: str, event_id: str, based_on_version: int, reason: str | None, member_hospital: str, actor: str) -> dict:
    ack = await db.acknowledgements.find_one({"ack_id": ack_id}, {"_id": 0})
    if ack is None or ack["hospital_id"] != member_hospital:
        raise api_error(404, "Acknowledgement not found for your hospital")
    incident_id, hospital_id = ack["incident_id"], ack["hospital_id"]
    async with _PAIR_LOCKS[(incident_id, hospital_id)]:
        ack = await db.acknowledgements.find_one({"ack_id": ack_id}, {"_id": 0})
        if (dup := await replay(event_id, incident_id, hospital_id)):
            return dup
        if not protocol.can_revoke(ack):
            raise api_error(409, f"Only the current active response can be revoked (this one is {ack['status']})", "NOT_ACTIVE")
        version = await _claim(event_id, incident_id, hospital_id, actor, based_on_version, ack_id)
        if version < 0:
            return await replay(event_id, incident_id, hospital_id)
        try:
            await db.incident_events.insert_one(_event(event_id, incident_id, hospital_id, version, "REVOKE", "PORTAL", actor, {"ack_id": ack_id, "reason": reason}))
        except DuplicateKeyError:
            await _reject_stale(event_id, incident_id, hospital_id, actor, based_on_version, version, claimed=True)
        now = now_utc()
        res = await db.acknowledgements.update_one({"ack_id": ack_id, "status": "ACTIVE"}, {"$set": protocol.revocation(version, now, reason)})
        if not res.modified_count:
            raise api_error(409, "This response changed while you were revoking it; reload", "NOT_ACTIVE")
        await audit(AuditEvent(actor=actor, action="RECEPTION_REVOKED", entity=f"incidents/{incident_id}",
                               before={"ack_id": ack_id, "status": "ACTIVE", "version": ack["version"]},
                               after={"ack_id": ack_id, "status": "REVOKED", "revoked_at_version": version, "hospital_id": hospital_id, "reason": reason}))
        await hub.broadcast("ack.revoked", {"incident_id": incident_id, "hospital_id": hospital_id, "version": version}, hospital_id=hospital_id)
        return {"duplicate": False, "accepted": True, "event_id": event_id, "ack_id": ack_id, "revoked_at_version": version}


async def affected_incidents(hospital_id: str) -> list[str]:
    requests = await db.verification_requests.find({"hospital_id": hospital_id}, {"_id": 0, "incident_id": 1, "hospital_id": 1}).to_list(5000)
    acks = await db.acknowledgements.find({"hospital_id": hospital_id, "status": "ACTIVE"}, {"_id": 0, "incident_id": 1, "hospital_id": 1, "status": 1}).to_list(5000)
    incidents = await db.incidents.find({"status": "ACTIVE"}, {"_id": 0, "incident_id": 1, "status": 1, "current_destination_id": 1}).to_list(5000)
    return protocol.affected_incidents(hospital_id, incidents, requests, acks)


async def report_restriction(*, event_id: str, hospital_id: str, scope: str, capabilities: list[str], actor: str) -> dict:
    if (dup := await replay(event_id, None, hospital_id)):
        return dup
    try:
        await db.processed_events.insert_one(ProcessedEvent(event_id=event_id, hospital_id=hospital_id).to_mongo())
    except DuplicateKeyError:
        return await replay(event_id, None, hospital_id)
    affected = await affected_incidents(hospital_id)
    for _ in range(10):
        last = await db.restrictions.find_one({"hospital_id": hospital_id}, sort=[("version", -1)], projection={"version": 1})
        r = Restriction(**protocol.restriction(hospital_id=hospital_id, scope=scope, capabilities=capabilities, version=(last["version"] + 1 if last else 1),
                                               now=now_utc(), reported_by=actor, event_id=event_id, affected=affected))
        try:
            await db.restrictions.insert_one(r.to_mongo())
            break
        except DuplicateKeyError:
            continue
    else:
        raise api_error(409, "Could not record the restriction; retry")
    await db.processed_events.update_one({"event_id": event_id}, {"$set": {"ref": f"{hospital_id}/v{r.version}"}})
    await audit(AuditEvent(actor=actor, action="RESTRICTION_REPORTED", entity=f"hospitals/{hospital_id}",
                           after={"version": r.version, "scope": scope, "capabilities_affected": capabilities, "affected_incidents": affected}))
    for incident_id in affected:
        v = await append_system_event(incident_id, hospital_id, "RESTRICTION", actor, {"restriction_version": r.version, "scope": scope, "capabilities_affected": capabilities})
        await audit(AuditEvent(actor=actor, action="RESTRICTION_NOTICE", entity=f"incidents/{incident_id}",
                               after={"hospital_id": hospital_id, "restriction_version": r.version, "event_version": v}))
    await hub.broadcast("restriction.reported", {"hospital_id": hospital_id, "version": r.version, "affected_incidents": affected}, hospital_id=hospital_id)
    return {"duplicate": False, "accepted": True, "event_id": event_id, "version": r.version, "affected_incidents": affected}


async def sweep_no_response(now: datetime | None = None) -> list[str]:
    """Server job: an unanswered request past its response window becomes NO_RESPONSE. Acknowledgements are untouched (SI-5)."""
    now = now or now_utc()
    candidates = await db.verification_requests.find({"status": {"$in": OPEN}, "response_due_at": {"$lte": now}}, {"_id": 0}).to_list(500)
    due_ids = set(protocol.no_response_due(candidates, now))
    due = [r for r in candidates if r["request_id"] in due_ids]
    marked = []
    for r in due:
        res = await db.verification_requests.update_one({"request_id": r["request_id"], "status": {"$in": OPEN}},
                                                        {"$set": {"status": "NO_RESPONSE", "no_response_at": now}})
        if not res.modified_count:
            continue
        v = await append_system_event(r["incident_id"], r["hospital_id"], "NO_RESPONSE", "SYSTEM:no-response-job", {"request_id": r["request_id"]})
        await audit(AuditEvent(actor="SYSTEM:no-response-job", action="NO_RESPONSE_RECORDED", entity=f"incidents/{r['incident_id']}",
                               after={"request_id": r["request_id"], "hospital_id": r["hospital_id"], "event_version": v}))
        await hub.broadcast("request.no_response", {"incident_id": r["incident_id"], "hospital_id": r["hospital_id"], "request_id": r["request_id"]},
                            hospital_id=r["hospital_id"])
        marked.append(r["request_id"])
    return marked
