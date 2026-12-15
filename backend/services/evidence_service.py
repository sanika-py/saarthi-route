"""Loads evidence inputs from the database and runs the pure engine. Never reads simulator ground truth (SI-7)."""
from datetime import datetime, timedelta

from core.db import db
from routing.stored_adapter import estimate
from uerp.evidence_engine import BROAD, evaluate

INPUT_EVENTS = ["REPORT", "NO_RESPONSE"]


def policy_filter(incident: dict, hospitals: list[dict]) -> list[dict]:
    """Declared capabilities must cover the authorised requirements; none set means the broad set."""
    required = set(incident.get("capability_requirements") or [])
    return [h for h in hospitals if (required <= set(h["declared_capabilities"]) if required else BROAD in h["declared_capabilities"])]


def _record(e: dict) -> dict:
    p = e.get("payload") or {}
    if e["type"] == "NO_RESPONSE":
        return {"hospital_id": e["hospital_id"], "incident_id": e["incident_id"], "dimension": "reception", "claim": "NO_RESPONSE",
                "source": "SYSTEM", "reported_at": e["received_at"]}
    return {"hospital_id": e["hospital_id"], "incident_id": e["incident_id"], "dimension": p.get("dimension"), "claim": p.get("claim"),
            "capability": p.get("capability"), "detail": p.get("detail"), "source": e.get("source"), "reported_at": e["received_at"]}


def _parse(v):
    return datetime.fromisoformat(v) if isinstance(v, str) else v


async def arrival_windows(incident: dict, hospitals: list[dict], now: datetime) -> dict:
    """Window fixed when the request was sent; otherwise the stored estimate from now."""
    windows = {}
    async for r in db.verification_requests.find({"incident_id": incident["incident_id"]}, {"_id": 0}).sort("created_at", 1):
        w = r.get("arrival_window")
        if isinstance(w, dict) and w.get("earliest_at"):
            windows[r["hospital_id"]] = {"earliest_at": _parse(w["earliest_at"]), "latest_at": _parse(w["latest_at"])}
    loc = incident["location"]
    for h in hospitals:
        if h["hospital_id"] not in windows:
            e = estimate(loc["lat"], loc["lng"], h["lat"], h["lng"])
            windows[h["hospital_id"]] = {"earliest_at": now + timedelta(minutes=e["eta_min_low"]), "latest_at": now + timedelta(minutes=e["eta_min_high"])}
    return windows


async def evaluate_incident(incident: dict, hospitals: list[dict], now: datetime) -> dict:
    iid = incident["incident_id"]
    hids = [h["hospital_id"] for h in hospitals]
    acks = await db.acknowledgements.find({"incident_id": iid, "hospital_id": {"$in": hids}}, {"_id": 0}).to_list(5000)
    restrictions = await db.restrictions.find({"hospital_id": {"$in": hids}, "active": True}, {"_id": 0}).to_list(1000)
    events = await db.incident_events.find({"incident_id": iid, "hospital_id": {"$in": hids}, "type": {"$in": INPUT_EVENTS},
                                            "created_at": {"$gte": incident["created_at"]}}, {"_id": 0}).to_list(5000)
    windows = await arrival_windows(incident, hospitals, now)
    return evaluate([_record(e) for e in events], acks, restrictions, incident, windows, now, hospitals=hospitals)
