import asyncio
import os
import re
from datetime import timedelta
from pathlib import Path

import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import DuplicateKeyError

from core.db import ensure_indexes
from models import Acknowledgement, ProcessedEvent, now_utc
from seed.seed import seed

TEST_DB = f"{os.environ['DB_NAME']}_unit_test_seed"
assert os.environ["DB_NAME"].endswith("_pytest")
assert TEST_DB != os.environ["DB_NAME"] and TEST_DB.endswith("_unit_test_seed")  # never touch the app database


def run_with_db(fn):
    async def go():
        client = AsyncIOMotorClient(os.environ["MONGO_URL"], tz_aware=True)
        database = client[TEST_DB]
        try:
            await client.drop_database(TEST_DB)
            return await fn(database)
        finally:
            await client.drop_database(TEST_DB)
            client.close()
    return asyncio.run(go())


def test_seed_twice_is_idempotent():
    async def body(database):
        first = await seed(database)
        second = await seed(database)
        return first, second

    first, second = run_with_db(body)
    assert first["hospitals"] == {"inserted": 12, "already_present": 0}
    assert first["incidents"] == {"inserted": 8, "already_present": 0}
    assert second["hospitals"] == {"inserted": 0, "already_present": 12}
    assert second["incidents"] == {"inserted": 0, "already_present": 8}
    assert first["counts"] == second["counts"]
    assert second["counts"]["users"] == 0
    assert second["non_participating"] == ["H-05", "H-07", "H-11"]


def test_unique_indexes_enforced():
    async def body(database):
        await ensure_indexes(database)
        await database.processed_events.insert_one(ProcessedEvent(event_id="e-1").to_mongo())
        with pytest.raises(DuplicateKeyError):
            await database.processed_events.insert_one(ProcessedEvent(event_id="e-1").to_mongo())
        t = now_utc()
        ack = dict(incident_id="INC-0001", hospital_id="H-01", evidence_source="PORTAL", response_type="ACK",
                   responder_ref="desk", confirmed_at=t, valid_from=t, valid_until=t + timedelta(minutes=20), version=1)
        await database.acknowledgements.insert_one(Acknowledgement(ack_id="a-1", **ack).to_mongo())
        with pytest.raises(DuplicateKeyError):
            await database.acknowledgements.insert_one(Acknowledgement(ack_id="a-2", **ack).to_mongo())
        await database.acknowledgements.insert_one(Acknowledgement(ack_id="a-3", **{**ack, "version": 2}).to_mongo())
        return await database.acknowledgements.count_documents({})

    assert run_with_db(body) == 2


def test_audit_store_has_no_update_or_delete_path():
    backend = Path(__file__).resolve().parents[2]
    pattern = re.compile(r"audit_events\.(update|replace|delete|find_one_and_(update|replace|delete)|bulk_write)")
    hits = [str(f) for f in backend.rglob("*.py") if "tests" not in f.parts and pattern.search(f.read_text())]
    assert not hits, hits
