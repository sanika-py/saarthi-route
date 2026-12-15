from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import Field, model_validator

from .base import BaseDocument


class AckEvidenceSource(str, Enum):
    PORTAL = "PORTAL"
    PHONE_RECORDED = "PHONE_RECORDED"


class AckResponseType(str, Enum):
    ACK = "ACK"
    ACK_LIMITED = "ACK_LIMITED"
    UNABLE_TO_CONFIRM = "UNABLE_TO_CONFIRM"


class AckStatus(str, Enum):
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"
    SUPERSEDED = "SUPERSEDED"


class Acknowledgement(BaseDocument):
    """Reception acknowledged by hospital. Never a bed reservation or admission guarantee (SI-9)."""

    ack_id: str = Field(min_length=1)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    evidence_source: AckEvidenceSource
    response_type: AckResponseType
    responder_ref: str = Field(min_length=1)
    confirmed_at: datetime
    valid_from: datetime
    valid_until: datetime
    limitations: list[str] = Field(default_factory=list)
    status: AckStatus = AckStatus.ACTIVE
    revoked_at_version: Optional[int] = None
    revoked_at: Optional[datetime] = None
    revoke_reason: Optional[str] = None
    request_id: Optional[str] = None
    event_id: Optional[str] = None
    recorded_by: Optional[str] = None

    @model_validator(mode="after")
    def check_rules(self):
        if self.valid_until <= self.valid_from:
            raise ValueError("valid_until must be after valid_from")
        if self.response_type == AckResponseType.ACK_LIMITED and not self.limitations:
            raise ValueError("ACK_LIMITED requires at least one limitation")
        if (self.status == AckStatus.REVOKED) != (self.revoked_at_version is not None):
            raise ValueError("revoked_at_version is set exactly when status is REVOKED")
        return self
