"""Tests for login-free DEMO_MODE and production auth preservation."""

import pytest


@pytest.fixture()
def real_auth_client(client):
    """Run requests through the real clerk_auth.require_user dependency."""
    import clerk_auth
    from server import app

    prev = app.dependency_overrides.pop(clerk_auth.require_user, None)
    try:
        yield client
    finally:
        if prev is not None:
            app.dependency_overrides[clerk_auth.require_user] = prev


def test_demo_mode_disabled_by_default_enforces_401(real_auth_client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    cfg = real_auth_client.get("/api/clerk/config")
    assert cfg.status_code == 200
    assert cfg.json()["demo_mode"] is False

    assert real_auth_client.get("/api/me").status_code == 401
    assert real_auth_client.get("/api/incidents").status_code == 401


def test_demo_mode_default_dispatcher_access(real_auth_client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")

    cfg = real_auth_client.get("/api/clerk/config")
    assert cfg.status_code == 200
    assert cfg.json()["demo_mode"] is True

    me = real_auth_client.get("/api/me")
    assert me.status_code == 200
    body = me.json()
    assert body["role"] == "DISPATCHER"
    assert body["user_id"] == "demo_dispatcher"

    incidents = real_auth_client.get("/api/incidents")
    assert incidents.status_code == 200
    assert len(incidents.json()) >= 8


def test_demo_mode_role_switching_enforces_rbac(real_auth_client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")

    # Hospital coordinator scoped to H-01
    hosp_headers = {"X-Demo-Role": "HOSPITAL_COORDINATOR", "X-Demo-Hospital": "H-01"}
    me_h = real_auth_client.get("/api/me", headers=hosp_headers)
    assert me_h.status_code == 200
    assert me_h.json()["role"] == "HOSPITAL_COORDINATOR"
    assert me_h.json()["hospital_id"] == "H-01"

    reqs = real_auth_client.get("/api/hospital/requests", headers=hosp_headers)
    assert reqs.status_code == 200
    assert real_auth_client.get("/api/incidents", headers=hosp_headers).status_code == 403

    # Ambulance viewer
    amb_headers = {"X-Demo-Role": "AMBULANCE_VIEWER"}
    amb = real_auth_client.get("/api/ambulance/AMB-02/status", headers=amb_headers)
    assert amb.status_code == 200
    assert real_auth_client.get("/api/incidents", headers=amb_headers).status_code == 403

    # Medical control
    mc_headers = {"X-Demo-Role": "MEDICAL_CONTROL"}
    assert real_auth_client.get("/api/incidents", headers=mc_headers).status_code == 200

    # Unknown role safely falls back to DISPATCHER (never ADMIN)
    fallback = real_auth_client.get("/api/me", headers={"X-Demo-Role": "ADMIN"})
    assert fallback.status_code == 200
    assert fallback.json()["role"] == "DISPATCHER"
