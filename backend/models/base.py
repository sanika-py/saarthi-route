from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, Optional

from bson import ObjectId
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

PyObjectId = Annotated[str, BeforeValidator(lambda v: str(v) if isinstance(v, ObjectId) else v)]


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class BaseDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid", use_enum_values=True)

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    created_at: datetime = Field(default_factory=now_utc)
    version: int = Field(default=1, ge=1)

    def to_mongo(self) -> dict[str, Any]:
        doc = self.model_dump(by_alias=True)
        if doc.get("_id") is None:
            doc.pop("_id", None)
        return doc

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]):
        return cls.model_validate(doc)


class DataSource(str, Enum):
    PUBLIC = "PUBLIC"
    SYNTHETIC = "SYNTHETIC"


class Capability(str, Enum):
    EMERGENCY_GENERAL = "EMERGENCY_GENERAL"
    TRAUMA_CENTRE = "TRAUMA_CENTRE"
    CATH_LAB = "CATH_LAB"
    STROKE_UNIT = "STROKE_UNIT"
    CT_SCAN = "CT_SCAN"
    NEUROSURGERY = "NEUROSURGERY"
    ICU = "ICU"
    BURNS_UNIT = "BURNS_UNIT"
    PAEDIATRIC_EMERGENCY = "PAEDIATRIC_EMERGENCY"
    OBSTETRIC_EMERGENCY = "OBSTETRIC_EMERGENCY"
    REPLANTATION_SURGERY = "REPLANTATION_SURGERY"


class Role(str, Enum):
    ADMIN = "ADMIN"
    DISPATCHER = "DISPATCHER"
    MEDICAL_CONTROL = "MEDICAL_CONTROL"
    HOSPITAL_COORDINATOR = "HOSPITAL_COORDINATOR"
    AMBULANCE_VIEWER = "AMBULANCE_VIEWER"
    PENDING = "PENDING"


class EvidenceState(str, Enum):
    UNKNOWN = "UNKNOWN"
    REPORTED = "REPORTED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    EXPIRED = "EXPIRED"
    CONFLICTING = "CONFLICTING"
    REVOKED = "REVOKED"
    CACHED = "CACHED"
    CLOSED = "CLOSED"
