"""Idempotent synthetic seed. Run from backend/: python -m seed.seed"""
import asyncio
import json
from pathlib import Path

from motor.motor_asyncio import AsyncIOMotorDatabase

from core.db import append_audit, db, ensure_indexes
from models import AuditEvent, Hospital, Incident

SEED_DIR = Path(__file__).resolve().parent


def load_hospitals() -> list[Hospital]:
    return [Hospital(**h) for h in json.loads((SEED_DIR / "hospitals.json").read_text())]


def load_incidents() -> list[Incident]:
    return [Incident(**i) for i in json.loads((SEED_DIR / "scenarios.json").read_text())]


async def _upsert(database: AsyncIOMotorDatabase, collection: str, key: str, docs) -> dict:
    inserted = 0
    for doc in docs:
        data = doc.to_mongo()
        res = await database[collection].update_one({key: data[key]}, {"$setOnInsert": data}, upsert=True)
        if res.upserted_id is not None:
            inserted += 1
            await append_audit(
                AuditEvent(actor="system:seed", action="SEED_INSERT", entity=f"{collection}/{data[key]}", after={key: data[key]}),
                database,
            )
    return {"inserted": inserted, "already_present": len(docs) - inserted}


async def seed(database: AsyncIOMotorDatabase = db) -> dict:
    await ensure_indexes(database)
    report = {
        "hospitals": await _upsert(database, "hospitals", "hospital_id", load_hospitals()),
        "incidents": await _upsert(database, "incidents", "incident_id", load_incidents()),
        "users": "0 seeded: accounts are created on first Google sign-in; first admin comes from ADMIN_EMAIL",
    }
    report["counts"] = {c: await database[c].count_documents({}) for c in ("hospitals", "incidents", "users", "audit_events")}
    report["non_participating"] = sorted(
        [h["hospital_id"] async for h in database.hospitals.find({"participating": False}, {"hospital_id": 1, "_id": 0})]
    )
    return report


if __name__ == "__main__":
    print(json.dumps(asyncio.run(seed()), indent=2))
