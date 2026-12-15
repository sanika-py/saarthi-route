from enum import Enum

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


class VerificationRequest(BaseDocument):
    request_id: str = Field(min_length=1)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    output: VerificationOutput
    rule_id: str = Field(pattern=r"^R[0-6]$")
    reason: str = Field(min_length=1)
    mandatory: bool = False
    status: VerificationStatus = VerificationStatus.PENDING

    @model_validator(mode="after")
    def mandatory_pre_alert(self):
        is_pre_alert = self.output == VerificationOutput.MANDATORY_PRE_ALERT
        if is_pre_alert != (self.rule_id == "R1") or is_pre_alert != self.mandatory:
            raise ValueError("MANDATORY_PRE_ALERT is exactly rule R1 and always mandatory (SI-8)")
        return self
