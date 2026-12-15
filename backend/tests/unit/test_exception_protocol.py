"""Step 07: Reception Exception Protocol pure functions."""
from datetime import datetime, timedelta, timezone

import pytest

from uerp import exception_protocol as p

T0 = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
BASE = dict(ack_id="A1", incident_id="INC-0100", hospital_id="H-01", responder_ref="desk", version=1, now=T0, valid_minutes=30)


def test_ack_and_limitations():
    a = p.acknowledgement(response_type="ACK", items=[], source="PORTAL", **BASE)
    assert a["valid_until"] == T0 + timedelta(minutes=30) and a["status"] == "ACTIVE" and a["confirmed_at"] == T0
    assert p.acknowledgement(response_type="ACK_LIMITED", items=[" No CT ", ""], source="PORTAL", **BASE)["limitations"] == ["No CT"]
    with pytest.raises(ValueError):
        p.acknowledgement(response_type="ACK_LIMITED", items=["  "], source="PORTAL", **BASE)
    with pytest.raises(ValueError):
        p.acknowledgement(response_type="ACK", items=["x"], source="PORTAL", **BASE)


def test_unable_to_confirm_and_phone_record():
    assert p.unable_to_confirm(items=[], source="PORTAL", **BASE)["response_type"] == "UNABLE_TO_CONFIRM"
    rec = p.phone_record(response_type="ACK", items=[], recorded_by="u1", **BASE)
    assert rec["evidence_source"] == "PHONE_RECORDED" and rec["recorded_by"] == "u1"
    with pytest.raises(ValueError):
        p.phone_record(response_type="ACK", items=[], **BASE)


def test_revocation_and_version_basis():
    a = p.acknowledgement(response_type="ACK", items=[], source="PORTAL", **BASE)
    assert p.can_revoke(a) and p.is_current_basis(1, a) and not p.is_current_basis(0, a)
    revoked = {**a, **p.revocation(2, T0, "closed")}
    assert not p.can_revoke(revoked) and p.response_version(revoked) == 2 and not p.is_current_basis(1, revoked)
    assert p.response_version(None) == 0


def test_no_response_and_restriction_and_affected():
    reqs = [{"request_id": "R1", "status": "SENT", "response_due_at": T0}, {"request_id": "R2", "status": "SENT", "response_due_at": T0 + timedelta(minutes=1)},
            {"request_id": "R3", "status": "RESPONDED", "response_due_at": T0}, {"request_id": "R4", "status": "SENT"}]
    assert p.no_response_due(reqs, T0) == ["R1"]
    r = p.restriction(hospital_id="H-01", scope=" CT down ", capabilities=["CT_SCAN"], version=2, now=T0, reported_by="c", event_id="e", affected=["INC-0100"])
    assert r["scope"] == "CT down" and r["version"] == 2 and r["active"]
    with pytest.raises(ValueError):
        p.restriction(hospital_id="H-01", scope=" ", capabilities=[], version=1, now=T0, reported_by="c", event_id="e", affected=[])
    incidents = [{"incident_id": "INC-1", "status": "ACTIVE"}, {"incident_id": "INC-2", "status": "ACTIVE", "current_destination_id": "H-01"},
                 {"incident_id": "INC-3", "status": "CLOSED"}, {"incident_id": "INC-4", "status": "ACTIVE"}]
    requests = [{"incident_id": "INC-1", "hospital_id": "H-01"}, {"incident_id": "INC-3", "hospital_id": "H-01"}, {"incident_id": "INC-4", "hospital_id": "H-02"}]
    assert p.affected_incidents("H-01", incidents, requests, []) == ["INC-1", "INC-2"]
