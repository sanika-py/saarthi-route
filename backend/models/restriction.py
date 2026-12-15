from datetime import datetime

from pydantic import Field

from .base import BaseDocument, Capability, now_utc


class Restriction(BaseDocument):
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    scope: str = Field(min_length=1)
    capabilities_affected: list[Capability] = Field(default_factory=list)
    reported_at: datetime = Field(default_factory=now_utc)
    active: bool = True
