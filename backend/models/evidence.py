from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import Field

from .base import BaseDocument, EvidenceState, now_utc


class EvidenceDimension(str, Enum):
    CAPABILITY = "capability"
    RECEPTION = "reception"
    TEMPORAL = "temporal"
    INTEGRITY = "integrity"


class EvidenceSource(str, Enum):
    REGISTRY = "REGISTRY"
    PORTAL = "PORTAL"
    PHONE_RECORDED = "PHONE_RECORDED"
    SYNTHETIC_FEED = "SYNTHETIC_FEED"
    DISPATCHER = "DISPATCHER"


class Evidence(BaseDocument):
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    dimension: EvidenceDimension
    state: EvidenceState = EvidenceState.UNKNOWN
    source: EvidenceSource
    reported_at: datetime = Field(default_factory=now_utc)
    detail: Optional[str] = None
