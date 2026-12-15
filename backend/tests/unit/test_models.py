from datetime import timedelta

import pytest
from pydantic import ValidationError

from models import (
    ALL_MODELS, Acknowledgement, AuditEvent, Decision, Hospital, Incident, Observation, User,
    VerificationRequest, now_utc,
)
from seed.seed import load_hospitals, load_incidents

LOC = {"lat": 19.05, "lng": 72.85, "locality": "test", "data_source": "SYNTHETIC", "location_reference": "Synthetic coordinate"}


def make_incident(**kw):
    base = dict(incident_id="INC-9001", patient_ref="SYN-PT-9001", ambulance_id="AMB-99", scenario="t", location=LOC)
    return Incident(**{**base, **kw})


def test_observation_defaults_to_unknown():
    o = Observation()
    assert (o.status, o.value, o.source) == ("UNKNOWN", None, "UNKNOWN")


def test_incident_all_unknown_is_valid_and_stays_unknown():
    inc = make_incident()
    assert inc.completeness_pct == 0
    assert all(o.status == "UNKNOWN" for o in inc.observations.values())
    assert inc.priority == "UNKNOWN"
    assert inc.current_destination_id is None


def test_completeness_counts_known_observations():
    inc = make_incident(observations={"chest_pain": {"value": "present", "status": "SUSPECTED", "source": "CALLER"}})
    assert inc.completeness_pct == 17


@pytest.mark.parametrize("bad", [{"status": "DIAGNOSED", "value": "x"}, {"status": "MAYBE"}])
def test_bad_observation_status_rejected(bad):
    with pytest.raises(ValidationError):
        Observation(**bad)


def test_unknown_with_value_rejected():
    with pytest.raises(ValidationError):
        Observation(status="UNKNOWN", value="present")


def test_unsupported_observation_key_rejected():
    with pytest.raises(ValidationError):
        make_incident(observations={"diagnosis": {"value": "x", "status": "ASSESSED", "source": "CREW"}})


def test_every_model_has_version_and_created_at():
    for name, model in ALL_MODELS.items():
        assert {"version", "created_at"} <= set(model.model_fields), name


def test_unknown_fields_rejected():
    with pytest.raises(ValidationError):
        Hospital(**{**load_hospitals()[0].model_dump(exclude={"id"}), "bed_count": 10})


def test_mandatory_pre_alert_rule_enforced():
    VerificationRequest(request_id="r", incident_id="INC-0001", hospital_id="H-01", output="MANDATORY_PRE_ALERT", rule_id="R1", reason="x", mandatory=True)
    with pytest.raises(ValidationError):
        VerificationRequest(request_id="r", incident_id="INC-0001", hospital_id="H-01", output="MANDATORY_PRE_ALERT", rule_id="R1", reason="x", mandatory=False)
    with pytest.raises(ValidationError):
        VerificationRequest(request_id="r", incident_id="INC-0001", hospital_id="H-01", output="VERIFY_FIRST", rule_id="R3", reason="x", mandatory=True)


def test_acknowledgement_rules():
    t = now_utc()
    base = dict(ack_id="a", incident_id="INC-0001", hospital_id="H-01", evidence_source="PORTAL", responder_ref="desk",
                confirmed_at=t, valid_from=t, valid_until=t + timedelta(minutes=30))
    Acknowledgement(**base, response_type="ACK")
    with pytest.raises(ValidationError):
        Acknowledgement(**{**base, "valid_until": t}, response_type="ACK")
    with pytest.raises(ValidationError):
        Acknowledgement(**base, response_type="ACK_LIMITED")
    with pytest.raises(ValidationError):
        Acknowledgement(**base, response_type="ACK", status="REVOKED")


def test_decision_requires_authorised_human_role():
    ok = dict(decision_id="d", incident_id="INC-0001", to_hospital_id="H-01", rationale="closest permitted")
    Decision(**ok, authorised_by={"user_id": "u", "role": "DISPATCHER"})
    for role in ("HOSPITAL_COORDINATOR", "AMBULANCE_VIEWER", "ADMIN", "SYSTEM"):
        with pytest.raises(ValidationError):
            Decision(**ok, authorised_by={"user_id": "u", "role": role})


def test_coordinator_requires_hospital():
    User(user_id="u1")
    with pytest.raises(ValidationError):
        User(user_id="u1", role="HOSPITAL_COORDINATOR")


def test_mongo_round_trip_maps_id():
    ev = AuditEvent(actor="t", action="a", entity="e")
    doc = ev.to_mongo()
    assert "_id" not in doc and "id" not in doc
    doc["_id"] = __import__("bson").ObjectId()
    assert isinstance(AuditEvent.from_mongo(doc).id, str)


def test_seed_files_valid():
    hospitals, incidents = load_hospitals(), load_incidents()
    assert 10 <= len(hospitals) <= 14
    assert len(incidents) == 8
    assert 2 <= sum(not h.participating for h in hospitals) <= 3
    assert len({h.hospital_id for h in hospitals}) == len(hospitals)
    assert all(i.current_destination_id is None for i in incidents)


def test_seed_scenarios_cover_required_cases():
    hospitals, incidents = load_hospitals(), load_incidents()
    by_id = {i.incident_id: i for i in incidents}
    assert by_id["INC-0001"].completeness_pct == 0
    caps = lambda h: set(h.declared_capabilities)
    burns = [h for h in hospitals if "BURNS_UNIT" in caps(h)]
    assert burns and not any(h.participating for h in burns)
    assert not any("REPLANTATION_SURGERY" in caps(h) for h in hospitals)
    assert "CATH_LAB" in by_id["INC-0002"].capability_requirements
    assert "TRAUMA_CENTRE" in by_id["INC-0003"].capability_requirements
