from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .base import BaseDocument, Capability, DataSource


class ObservationStatus(str, Enum):
    UNKNOWN = "UNKNOWN"
    SUSPECTED = "SUSPECTED"
    ASSESSED = "ASSESSED"


class ObservationSource(str, Enum):
    UNKNOWN = "UNKNOWN"
    CALLER = "CALLER"
    DISPATCHER = "DISPATCHER"
    CREW = "CREW"


class ObservationKey(str, Enum):
    AGE_BAND = "age_band"
    CONSCIOUSNESS = "consciousness"
    BREATHING = "breathing"
    CHEST_PAIN = "chest_pain"
    MAJOR_BLEEDING = "major_bleeding"
    MECHANISM = "mechanism"


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    value: Optional[str] = None
    status: ObservationStatus = ObservationStatus.UNKNOWN
    source: ObservationSource = ObservationSource.UNKNOWN

    @model_validator(mode="after")
    def value_matches_status(self):
        if self.status == ObservationStatus.UNKNOWN and self.value is not None:
            raise ValueError("UNKNOWN observation must not carry a value")
        if self.status != ObservationStatus.UNKNOWN and not self.value:
            raise ValueError("SUSPECTED/ASSESSED observation needs a value")
        return self


def _all_unknown() -> dict[str, Observation]:
    return {k.value: Observation() for k in ObservationKey}


class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    UNKNOWN = "UNKNOWN"


class IncidentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class IncidentLocation(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    lat: float = Field(ge=18.85, le=19.35)
    lng: float = Field(ge=72.75, le=73.10)
    locality: str
    data_source: DataSource
    location_reference: str


class Incident(BaseDocument):
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    patient_ref: str = Field(pattern=r"^SYN-PT-\d{4}$")
    scenario: str
    priority: Priority = Priority.UNKNOWN
    observations: dict[str, Observation] = Field(default_factory=_all_unknown)
    completeness_pct: int = 0
    capability_requirements: list[Capability] = Field(default_factory=list)
    current_destination_id: Optional[str] = None
    ambulance_id: str = Field(pattern=r"^AMB-\d{2}$")
    status: IncidentStatus = IncidentStatus.ACTIVE
    location: IncidentLocation
    synthetic_record: bool = True

    @model_validator(mode="after")
    def fill_and_score(self):
        allowed = {k.value for k in ObservationKey}
        unknown_keys = set(self.observations) - allowed
        if unknown_keys:
            raise ValueError(f"unsupported observation keys: {sorted(unknown_keys)}")
        for key in allowed:
            self.observations.setdefault(key, Observation())
        known = sum(1 for o in self.observations.values() if o.status != ObservationStatus.UNKNOWN)
        self.completeness_pct = round(100 * known / len(ObservationKey))
        return self
