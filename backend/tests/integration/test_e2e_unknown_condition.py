"""Step 11: Full End-to-End Integration Test with an Unknown-Condition Patient.
Flow:
  incident created (all UNKNOWN) -> evidence incomplete -> selective verification ->
  initial human destination -> hospital acknowledges with limitations ->
  simulated disruption -> revocation -> proposal -> human accepts ->
  ambulance view updates -> outcome recorded -> reconciliation."""
import uuid

from tests.api.conftest import as_user


def test_e2e_unknown_condition_full_lifecycle(client):
    # 1. Create incident with all-UNKNOWN observations and no capability requirements (SI-6)
    created = client.post(
        "/api/incidents",
        json={
            "scenario": "E2E_UNKNOWN_CONDITION_PATIENT",
            "priority": "UNKNOWN",
            "capability_requirements": [],
            "ambulance_id": "AMB-91",
            "location": {"lat": 19.0192269, "lng": 72.8428479, "locality": "Dadar", "data_source": "SYNTHETIC", "location_reference": "Synthetic test point"},
        },
        headers=as_user("u_dispatch"),
    )
    assert created.status_code == 201, created.text
    inc = created.json()
    iid = inc["incident_id"]
    assert inc["completeness_pct"] == 0
    assert inc["current_destination_id"] is None
    assert all(o["status"] == "UNKNOWN" for o in inc["observations"].values())

    # 2. Evidence incomplete & broad permissible set (none acknowledged yet)
    cands = client.get(f"/api/incidents/{iid}/candidates", headers=as_user("u_dispatch")).json()
    assert cands["broad_set"] is True and len(cands["candidates"]) == 12
    assert all(c["evidence"]["state"] in ("UNKNOWN", "REPORTED") for c in cands["candidates"])

    # 3. Selective verification (R1 mandatory pre-alert + R3 verify-first, non-blocking SI-2)
    ver = client.post(f"/api/incidents/{iid}/verification", headers=as_user("u_dispatch"))
    assert ver.status_code == 201, ver.text
    assert any(r["mandatory"] is True and r["rule_id"] == "R1" for r in ver.json()["created"])

    # 4. Human authorises initial destination H-01 (SI-1)
    init_dec = client.post(
        "/api/decisions",
        json={"incident_id": iid, "to_hospital_id": "H-01", "rationale": "Nearest general emergency hospital"},
        headers=as_user("u_dispatch"),
    )
    assert init_dec.status_code == 201, init_dec.text
    amb_before = client.get("/api/ambulance/AMB-91/status", headers=as_user("u_amb")).json()
    assert amb_before["destination"]["hospital_id"] == "H-01"

    # Privacy check: coordinator sees ONLY own hospital and minimum necessary data (no observation values)
    hosp_reqs = client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()
    own_card = next(r for r in hosp_reqs["requests"] if r["incident_id"] == iid)
    assert set(own_card["observation_statuses"].values()) == {"UNKNOWN"}
    assert "observations" not in own_card and "patient_ref" not in own_card

    # 5. Hospital H-01 acknowledges with limitations
    ack_resp = client.post(
        "/api/acknowledgements",
        json={
            "event_id": str(uuid.uuid4()),
            "incident_id": iid,
            "hospital_id": "H-01",
            "response_type": "ACK_LIMITED",
            "limitations": ["No CT scanner until 22:00"],
            "valid_minutes": 60,
            "based_on_version": own_card["response_version"],
        },
        headers=as_user("u_coord1"),
    )
    assert ack_resp.status_code == 200, ack_resp.text
    ack = ack_resp.json()["acknowledgement"]

    # 6. Simulated traffic disruption (+15 min on H-01) -> proposal created, destination STILL H-01 (SI-1)
    dis = client.post(
        f"/api/incidents/{iid}/disruptions",
        json={"hospital_id": "H-01", "delay_multiplier": 1.6, "delay_minutes": 15, "reason": "E2E corridor flood"},
        headers=as_user("u_dispatch"),
    )
    assert dis.status_code == 201, dis.text
    assert client.get(f"/api/incidents/{iid}", headers=as_user("u_dispatch")).json()["current_destination_id"] == "H-01"

    # 7. Hospital H-01 revokes acknowledgement -> Evidence Engine shows REVOKED (SI-3)
    rev = client.post(
        f"/api/acknowledgements/{ack['ack_id']}/revoke",
        json={"event_id": str(uuid.uuid4()), "based_on_version": ack["version"], "reason": "ED at capacity"},
        headers=as_user("u_coord1"),
    )
    assert rev.status_code == 200, rev.text
    ev_h01 = next(h for h in client.get(f"/api/incidents/{iid}/evidence", headers=as_user("u_dispatch")).json()["hospitals"] if h["hospital_id"] == "H-01")
    assert ev_h01["display_state"] == "REVOKED"

    # 8. Proposal exists; destination STILL H-01 until human accepts
    props = client.get(f"/api/incidents/{iid}/proposals", headers=as_user("u_dispatch")).json()
    pending = [p for p in props["proposals"] if p["status"] == "PENDING"]
    assert len(pending) >= 1
    chosen_prop = pending[0]
    assert chosen_prop["candidate_hospital_id"] != "H-01"
    assert client.get("/api/ambulance/AMB-91/status", headers=as_user("u_amb")).json()["destination"]["hospital_id"] == "H-01"

    # 9. Human dispatcher accepts proposal -> ambulance view updates ONLY after acceptance
    accept = client.post(
        "/api/decisions",
        json={"incident_id": iid, "to_hospital_id": chosen_prop["candidate_hospital_id"], "proposal_id": chosen_prop["proposal_id"]},
        headers=as_user("u_dispatch"),
    )
    assert accept.status_code == 201, accept.text
    amb_after = client.get("/api/ambulance/AMB-91/status", headers=as_user("u_amb")).json()
    assert amb_after["destination"]["hospital_id"] == chosen_prop["candidate_hospital_id"]

    # 10. Outcome recorded & reconciled
    out = client.post(
        "/api/outcomes",
        json={
            "incident_id": iid,
            "arrival_at": "2026-06-15T10:35:00Z",
            "handover_at": "2026-06-15T10:42:00Z",
            "reception_as_expected": True,
            "capability_mismatch": False,
            "destination_changed": True,
            "further_transfer": False,
            "outcome_source": "DISPATCHER_RECORDED",
        },
        headers=as_user("u_dispatch"),
    )
    assert out.status_code == 201, out.text
    assert out.json()["reconciliation"]["reconciliation_status"] == "RECONCILED_AS_EXPECTED"
