"""Login-free synthetic demo-mode personas (explicitly enabled ONLY when DEMO_MODE=true).
Production authentication (Clerk JWT + DB RBAC) remains enabled by default when DEMO_MODE is unset or false."""
import os
import re

DEMO_ROLES = {
    "DISPATCHER": {
        "user_id": "demo_dispatcher",
        "email": "demo.dispatcher@saarthi.local",
        "role": "DISPATCHER",
        "hospital_id": None,
    },
    "HOSPITAL_COORDINATOR": {
        "user_id": "demo_hospital_h01",
        "email": "demo.hospital.h01@saarthi.local",
        "role": "HOSPITAL_COORDINATOR",
        "hospital_id": "H-01",
    },
    "AMBULANCE_VIEWER": {
        "user_id": "demo_ambulance",
        "email": "demo.ambulance@saarthi.local",
        "role": "AMBULANCE_VIEWER",
        "hospital_id": None,
    },
    "MEDICAL_CONTROL": {
        "user_id": "demo_medical_control",
        "email": "demo.medctl@saarthi.local",
        "role": "MEDICAL_CONTROL",
        "hospital_id": None,
    },
}

_HOSP_RE = re.compile(r"^H-\d{2}$")


def is_demo_mode() -> bool:
    return os.environ.get("DEMO_MODE", "false").strip().lower() == "true"


def demo_member(role: str | None = None, hospital_id: str | None = None) -> dict:
    key = (role or "DISPATCHER").strip().upper()
    base = DEMO_ROLES.get(key, DEMO_ROLES["DISPATCHER"])
    member = {**base, "env": "demo", "is_demo": True}
    if member["role"] == "HOSPITAL_COORDINATOR" and hospital_id and _HOSP_RE.match(hospital_id.strip()):
        hid = hospital_id.strip()
        member["hospital_id"] = hid
        member["user_id"] = f"demo_hospital_{hid.lower()}"
        member["email"] = f"demo.hospital.{hid.lower()}@saarthi.local"
    return member
