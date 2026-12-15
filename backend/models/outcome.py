from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import Field

from .base import BaseDocument


class OutcomeSource(str, Enum):
    DISPATCHER_RECORDED = "DISPATCHER_RECORDED"
    SYNTHETIC = "SYNTHETIC"


class Outcome(BaseDocument):
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    arrival_at: Optional[datetime] = None
    handover_at: Optional[datetime] = None
    reception_as_expected: Optional[bool] = None
    capability_mismatch: bool = False
    destination_changed: bool = False
    further_transfer: bool = False
    mismatch_reason: Optional[str] = None
    outcome_source: OutcomeSource
