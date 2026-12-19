import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
load_dotenv(BACKEND / ".env")
# Keep production auth active during pytest unless a test explicitly enables DEMO_MODE.
os.environ["DEMO_MODE"] = "false"
# Every test runs against a separate database per test process; the app database is never touched.
base = os.environ.setdefault("SAARTHI_BASE_DB_NAME", os.environ["DB_NAME"])
os.environ["DB_NAME"] = f"{base}_{os.environ.get('PYTEST_XDIST_WORKER', 'main')}_pytest"

USERS = {
    "u_admin": {"role": "ADMIN"},
    "u_dispatch": {"role": "DISPATCHER"},
    "u_medctl": {"role": "MEDICAL_CONTROL"},
    "u_coord1": {"role": "HOSPITAL_COORDINATOR", "hospital_id": "H-01"},
    "u_coord2": {"role": "HOSPITAL_COORDINATOR", "hospital_id": "H-02"},
    "u_amb": {"role": "AMBULANCE_VIEWER"},
    "u_pending": {"role": "PENDING"},
}


@pytest.fixture(scope="session")
def client():
    from fastapi import HTTPException, Request
    from fastapi.testclient import TestClient

    import clerk_auth
    assert os.environ["DB_NAME"].endswith("_pytest")
    from core.db import db
    from seed.seed import seed
    from server import app

    def fake_user(request: Request):
        uid = request.headers.get("x-test-user")
        if not uid:
            raise HTTPException(status_code=401, detail="Not signed in")
        return {"user_id": uid}

    app.dependency_overrides[clerk_auth.require_user] = fake_user
    with TestClient(app) as c:
        async def prep():
            await db.client.drop_database(os.environ["DB_NAME"])
            await seed(db)
            for uid, extra in USERS.items():
                await db.users.update_one(
                    {"user_id": uid},
                    {"$set": {"email": f"{uid}@example.com", "env": "preview", "version": 1, "hospital_id": None, **extra}},
                    upsert=True,
                )
        c.portal.call(prep)
        yield c

        async def cleanup():
            await db.client.drop_database(os.environ["DB_NAME"])
        c.portal.call(cleanup)
    app.dependency_overrides.clear()


@pytest.fixture
def ws_tokens(monkeypatch):
    from core.db import db
    from routes import ws as ws_route

    async def member_from_token(token):
        doc = await db.users.find_one({"user_id": token}, {"_id": 0})
        return None if not doc or doc["role"] == "PENDING" else doc

    monkeypatch.setattr(ws_route, "member_from_token", member_from_token)
