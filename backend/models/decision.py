from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import BaseDocument


class AuthorisedBy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1)
    role: Literal["DISPATCHER", "MEDICAL_CONTROL"]


class Decision(BaseDocument):
    """The only record that may set an incident destination (SI-1)."""

    decision_id: str = Field(min_length=1)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    from_hospital_id: Optional[str] = None
    to_hospital_id: str = Field(pattern=r"^H-\d{2}$")
    authorised_by: AuthorisedBy
    rationale: str = Field(min_length=1)
    consequences_shown: dict[str, Any] = Field(default_factory=dict)


class ProposalStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"


class Proposal(BaseDocument):
    proposal_id: str = Field(min_length=1)
    incident_id: str = Field(pattern=r"^INC-\d{4}$")
    trigger: str = Field(min_length=1)
    candidate_hospital_id: str = Field(pattern=r"^H-\d{2}$")
    consequences: dict[str, Any] = Field(default_factory=dict)
    status: ProposalStatus = ProposalStatus.PENDING
