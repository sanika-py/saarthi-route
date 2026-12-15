from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import Field, model_validator

from .base import BaseDocument


class VerificationOutput(str, Enum):
    ABSTAIN = "ABSTAIN"
    MANDATORY_PRE_ALERT = "MANDATORY_PRE_ALERT"
    ESCALATE = "ESCALATE"
    VERIFY_FIRST = "VERIFY_FIRST"
    OPTIONAL_FOLLOW_UP = "OPTIONAL_FOLLOW_UP"
    NO_ROUTINE_VERIFICATION = "NO_ROUTINE_VERIFICATION"


class VerificationStatus(str, Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    RESPONDED = "RESPONDED"
    NO_RESPONSE = "NO_RESPONSE"
    CANCELLED = "CANCELLED"


class RequestOrigin(str, Enum):
    ENGINE = "ENGINE"
    DISPATCHER = "DISPATCHER"


class VerificationRequest(BaseDocument):
    """ENGINE requests carry a rule (Step 08). DISPATCHER requests are manual reception requests and carry none."""

    request_id: str = Field(min_length=1)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    origin: RequestOrigin = RequestOrigin.ENGINE
    output: Optional[VerificationOutput] = None
    rule_id: Optional[str] = Field(default=None, pattern=r"^R[0-6]$")
    reason: str = Field(min_length=1)
    mandatory: bool = False
    status: VerificationStatus = VerificationStatus.PENDING
    requested_by: Optional[str] = None
    arrival_window: Optional[dict] = None
    response_due_at: Optional[datetime] = None
    responded_at: Optional[datetime] = None
    no_response_at: Optional[datetime] = None

    @model_validator(mode="after")
    def mandatory_pre_alert(self):
        if self.origin == RequestOrigin.DISPATCHER:
            if self.output is not None or self.rule_id is not None or self.mandatory:
                raise ValueError("Manual dispatcher requests carry no rule output and are never the mandatory pre-alert")
            return self
        if self.output is None or self.rule_id is None:
            raise ValueError("Engine requests need an output and a rule_id")
        is_pre_alert = self.output == VerificationOutput.MANDATORY_PRE_ALERT
        if is_pre_alert != (self.rule_id == "R1") or is_pre_alert != self.mandatory:
            raise ValueError("MANDATORY_PRE_ALERT is exactly rule R1 and always mandatory (SI-8)")
        return self
