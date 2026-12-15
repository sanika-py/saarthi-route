from datetime import datetime
from typing import Optional

from pydantic import Field

from .base import BaseDocument, Capability, now_utc


class Restriction(BaseDocument):
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    scope: str = Field(min_length=1)
    capabilities_affected: list[Capability] = Field(default_factory=list)
    reported_at: datetime = Field(default_factory=now_utc)
    active: bool = True
    reported_by: Optional[str] = None
    event_id: Optional[str] = None
    affected_incidents: list[str] = Field(default_factory=list)
