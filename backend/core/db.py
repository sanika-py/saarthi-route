import logging
import os
from pathlib import Path

import certifi
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel

from models import AuditEvent

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

_mongo_url = os.environ["MONGO_URL"]
_mongo_kwargs = {"tz_aware": True, "serverSelectionTimeoutMS": 10000}
if _mongo_url.startswith("mongodb+srv://") or "tls=true" in _mongo_url.lower():
    _mongo_kwargs["tlsCAFile"] = certifi.where()

client = AsyncIOMotorClient(_mongo_url, **_mongo_kwargs)
db = client[os.environ["DB_NAME"]]

# One entry per collection: every field a route filters, sorts or dedupes on.
INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel([("user_id", ASCENDING)], name="user_id", unique=True)],
    "hospitals": [IndexModel([("hospital_id", ASCENDING)], name="hospital_id", unique=True)],
    "incidents": [
        IndexModel([("incident_id", ASCENDING)], name="incident_id", unique=True),
        IndexModel([("status", ASCENDING)], name="status"),
    ],
    "evidence": [IndexModel([("incident_id", ASCENDING), ("hospital_id", ASCENDING), ("dimension", ASCENDING), ("version", DESCENDING)], name="incident_hospital_dim_version")],
    "acknowledgements": [
        IndexModel([("ack_id", ASCENDING)], name="ack_id", unique=True),
        IndexModel([("incident_id", ASCENDING), ("hospital_id", ASCENDING), ("version", ASCENDING)], name="incident_hospital_version", unique=True),
    ],
    "verification_requests": [
        IndexModel([("request_id", ASCENDING)], name="request_id", unique=True),
        IndexModel([("incident_id", ASCENDING)], name="incident_id"),
    ],
    "decisions": [
        IndexModel([("decision_id", ASCENDING)], name="decision_id", unique=True),
        IndexModel([("incident_id", ASCENDING), ("created_at", DESCENDING)], name="incident_created"),
    ],
    "proposals": [
        IndexModel([("proposal_id", ASCENDING)], name="proposal_id", unique=True),
        IndexModel([("incident_id", ASCENDING), ("status", ASCENDING)], name="incident_status"),
    ],
    "restrictions": [IndexModel([("hospital_id", ASCENDING), ("version", ASCENDING)], name="hospital_version", unique=True)],
    "outcomes": [IndexModel([("incident_id", ASCENDING)], name="incident_id", unique=True)],
    "audit_events": [
        IndexModel([("event_id", ASCENDING)], name="event_id", unique=True),
        IndexModel([("created_at", DESCENDING)], name="created_desc"),
    ],
    "processed_events": [IndexModel([("event_id", ASCENDING)], name="event_id", unique=True)],
    "incident_events": [IndexModel([("incident_id", ASCENDING), ("hospital_id", ASCENDING), ("version", ASCENDING)], name="incident_hospital_version", unique=True)],
}


async def ensure_indexes(database: AsyncIOMotorDatabase = db) -> None:
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await database[collection].create_indexes([model])
            except Exception as exc:  # never block boot on an index; the log names what to fix
                logging.getLogger(__name__).error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)


async def append_audit(event: AuditEvent, database: AsyncIOMotorDatabase = db) -> None:
    # Append-only by design: this module exposes no update or delete for audit_events.
    await database.audit_events.insert_one(event.to_mongo())
