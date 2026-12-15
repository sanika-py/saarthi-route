"""Step 07: Evidence-Aware Reception Engine, table-driven with an injected clock. No database."""
import ast
import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from uerp import evidence_engine as eng
from uerp.evidence_engine import evaluate

T0 = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
INC = {"incident_id": "INC-0100", "capability_requirements": ["CATH_LAB"]}
H = {"hospital_id": "H-01", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB", "ICU"], "participating": True}
WIN = {"H-01": {"earliest_at": T0 + timedelta(minutes=10), "latest_at": T0 + timedelta(minutes=20)}}


def ack(version=1, rtype="ACK", status="ACTIVE", minutes=60, at=T0, incident="INC-0100", source="PORTAL", **kw):
    return {"ack_id": f"A{version}{status}", "incident_id": incident, "hospital_id": "H-01", "evidence_source": source, "response_type": rtype,
            "confirmed_at": at, "valid_from": at, "valid_until": at + timedelta(minutes=minutes), "limitations": kw.pop("limitations", []),
            "version": version, "status": status, "revoked_at_version": kw.pop("revoked_at_version", None), **kw}


def restriction(caps=(), at=T0 + timedelta(minutes=2), version=1):
    return {"hospital_id": "H-01", "scope": "TEST_ scope", "capabilities_affected": list(caps), "reported_at": at, "active": True, "version": version}


def report(dimension, claim, at=T0 + timedelta(minutes=3), **kw):
    return {"hospital_id": "H-01", "incident_id": "INC-0100", "dimension": dimension, "claim": claim, "source": "SYNTHETIC_FEED", "reported_at": at, **kw}


def run(records=(), acks=(), restrictions=(), now=T0 + timedelta(minutes=5), incident=INC, window=WIN, cached=None):
    return evaluate(list(records), list(acks), list(restrictions), incident, window, now, hospitals=[H], cached_age_min=cached)["H-01"]


CASES = [
    ("unknown stays unknown", {}, "UNKNOWN", "E-REC-0"),
    ("acknowledged inside window", {"acks": [ack()]}, "ACKNOWLEDGED", "E-REC-7"),
    ("expired after window", {"acks": [ack(minutes=30)], "now": T0 + timedelta(minutes=31)}, "EXPIRED", "E-REC-4"),
    ("expired at exact boundary", {"acks": [ack(minutes=30)], "now": T0 + timedelta(minutes=30)}, "EXPIRED", "E-REC-4"),
    ("valid one second before boundary", {"acks": [ack(minutes=30)], "now": T0 + timedelta(minutes=30) - timedelta(seconds=1)}, "ACKNOWLEDGED", "E-REC-7"),
    ("revoked", {"acks": [ack(status="REVOKED", revoked_at_version=2)]}, "REVOKED", "E-REC-2"),
    ("revoked then older ack arrives stays revoked", {"acks": [ack(status="REVOKED", revoked_at_version=2), ack(version=1)]}, "REVOKED", "E-REC-2"),
    ("newer ack after revocation restores", {"acks": [ack(status="REVOKED", revoked_at_version=2), ack(version=3)]}, "ACKNOWLEDGED", "E-REC-7"),
    ("superseded ignored", {"acks": [ack(version=1, status="SUPERSEDED"), ack(version=2, rtype="UNABLE_TO_CONFIRM")]}, "UNKNOWN", "E-REC-3"),
    ("conflicting sources on reception", {"acks": [ack()], "records": [report("reception", "UNAVAILABLE")]}, "CONFLICTING", "E-REC-6"),
    ("later general restriction conflicts", {"acks": [ack()], "restrictions": [restriction()]}, "CONFLICTING", "E-REC-6"),
    ("restriction contradicts capability", {"restrictions": [restriction(["CATH_LAB"])]}, "CONFLICTING", "E-CAP-2"),
    ("feed denies required capability", {"records": [report("capability", "UNAVAILABLE", capability="CATH_LAB")]}, "CONFLICTING", "E-CAP-3"),
    ("feed reports reception only", {"records": [report("reception", "AVAILABLE")]}, "REPORTED", "E-REC-8"),
    ("silence is not acceptance", {"records": [report("reception", "NO_RESPONSE")]}, "UNKNOWN", "E-REC-1"),
    ("cached labelled with age", {"acks": [ack()], "cached": 7}, "CACHED", "E-CACHE-1"),
    ("cached never hides revocation", {"acks": [ack(status="REVOKED", revoked_at_version=2)], "cached": 7}, "REVOKED", "E-REC-2"),
    ("ack for another incident is out of scope", {"acks": [ack(incident="INC-0999")]}, "UNKNOWN", "E-REC-0"),
]


@pytest.mark.parametrize("name,kw,state,rule", CASES, ids=[c[0] for c in CASES])
def test_state_table(name, kw, state, rule):
    r = run(**kw)
    assert (r["display_state"], r["rule_id"]) == (state, rule), r["explanation"]
    assert r["explanation"]
    for d in r["dimensions"].values():
        assert d["rule_id"] and d["explanation"] and d["state"] in eng.PRECEDENCE


def test_all_seven_display_states_reached():
    assert {state for _, _, state, _ in CASES} == set(eng.PRECEDENCE)


def test_arrival_window_not_covered_is_reported_for_decisions():
    r = run(acks=[ack(minutes=15)])
    assert r["display_state"] == "ACKNOWLEDGED" and r["arrival_window_covered"] is False
    assert r["decision_state"] == "REPORTED" and r["label"] == "Acknowledged — arrival window not covered"
    assert r["dimensions"]["temporal"]["rule_id"] == "E-TMP-6"
    covered = run(acks=[ack(minutes=60)])
    assert covered["arrival_window_covered"] is True and covered["decision_state"] == "ACKNOWLEDGED"


def test_four_dimensions_tracked_separately():
    r = run(acks=[ack()], restrictions=[restriction(["CATH_LAB"])])
    dims = r["dimensions"]
    assert set(dims) == {"capability", "reception", "temporal", "integrity"}
    assert dims["capability"]["state"] == "CONFLICTING" and dims["reception"]["state"] == "ACKNOWLEDGED"
    assert dims["temporal"]["state"] == "ACKNOWLEDGED" and dims["integrity"]["rule_id"] == "E-INT-3"
    assert r["display_state"] == "CONFLICTING" and r["conflicts"]


def test_older_record_after_revocation_flagged_in_integrity():
    r = run(acks=[ack(status="REVOKED", revoked_at_version=2), ack(version=1)])
    assert r["dimensions"]["integrity"]["rule_id"] == "E-INT-2" and r["revoked"]["at_version"] == 2


def test_expired_never_current_and_not_covered_by_cache():
    r = run(acks=[ack(minutes=30)], now=T0 + timedelta(minutes=45), cached=3)
    assert r["display_state"] == "EXPIRED" and r["expired"] is True and r["decision_state"] != "ACKNOWLEDGED"


def test_purity_same_inputs_same_outputs_no_mutation():
    args = dict(records=[report("reception", "UNAVAILABLE")], acks=[ack(), ack(version=0 + 2, status="SUPERSEDED")], restrictions=[restriction(["CATH_LAB"])])
    frozen = copy.deepcopy(args)
    a, b = run(**args), run(**args)
    assert a == b and args == frozen


def test_uerp_package_has_no_db_or_simulator_imports():
    allowed = {"datetime", "uerp", "uerp.evidence_engine"}
    for path in Path(__file__).resolve().parents[2].joinpath("uerp").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [n.name for n in node.names] if isinstance(node, ast.Import) else [node.module]
                assert all(n in allowed for n in names), f"{path.name} imports {names}"


def test_no_forbidden_wording_in_any_output():
    for _, kw, _, _ in CASES:
        text = json.dumps(run(**kw), default=str).lower()
        for word in ("guaranteed", "reserved", "confirmed bed"):
            assert word not in text


def test_registry_capability_alone_is_not_reception_evidence():
    r = run()
    assert r["dimensions"]["capability"]["state"] == "REPORTED" and r["display_state"] == "UNKNOWN"
    missing = evaluate([], [], [], {"incident_id": "INC-0100", "capability_requirements": ["BURNS_UNIT"]}, WIN, T0, hospitals=[H])["H-01"]
    assert missing["dimensions"]["capability"]["rule_id"] == "E-CAP-0"
